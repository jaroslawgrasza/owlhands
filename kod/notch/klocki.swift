// Klocki: z tych samych części Sowa składa każdy widget, czy pisze go linijka po linijce, czy programem. Klocek mówi tylko, co ma być widać.
// Jak to stoi obok siebie, jak wchodzi, jak się zmienia i jak odpowiada na palec, wie wyłącznie ten plik, więc wszystko zachowuje się jednakowo.
//
// Zmiana nie jest nowym rysunkiem. Klocek poznaje się po tym, czym jest, i przejeżdża ze starego stanu w nowy: cyfra się przewija, udział
// jedzie, a wiersz zsuwa się niżej, żeby zrobić miejsce następnemu.

import AppKit

enum Klocek {
    struct Skala { var nazwa = "", v: Double = 0, od: Double = 0, do_: Double = 1, krok: Double = 0, jednostka = "" }
    struct Slup { let x: String, y: F }
    case tekst(String), drobny(String), uwaga(String), punkt(String), wielki(String), kreska
    case liczba(String, String)                      // wartość i to, co znaczy
    case para(String, String, F?)                    // nazwa, wartość, udział
    case pozycja(String, Bool?, Bool)                // rzecz, czy zrobiona, czy da się kliknąć
    case przyciski([String], Int?, Int?)             // napisy, ile w rzędzie, który jasny
    case suwak(Skala), licznik(Skala)
    case przelacznik(String, Bool), wybor(String, [String], Int)
    case wykres([Slup], String, Int?), slupki([Slup], String)
    case pierscien(F, String)
    case obraz(Zdjecie?, String)
    case plotno(F, Bool, String?)                    // wysokość, czy się rusza, opis (gdy reaguje na palec)

    // Jednostka i podpis punktu to parę słów. Dłuższe wypchnęłyby liczbę poza wyspę, więc skracają się tu, raz dla tablicy i dla mini aplikacji.
    var wMiare: Klocek {
        func j(_ t: String) -> String { t.count < 10 ? t : Napisy.skroc(t, do: 96, Zlozony.pismo(13.5, .medium)) }
        func d(_ s: [Slup]) -> [Slup] { s.contains { $0.x.count > 14 } ? s.map { Slup(x: Napisy.skroc($0.x, do: 120, Zlozony.pismo(12.5, .medium)), y: $0.y) } : s }
        switch self {
        case .suwak(var s): s.jednostka = j(s.jednostka); return .suwak(s)
        case .licznik(var s): s.jednostka = j(s.jednostka); return .licznik(s)
        case .wykres(let p, let m, let w): return .wykres(d(p), j(m), w)
        case .slupki(let p, let m): return .slupki(d(p), j(m))
        default: return self
        }
    }

    var rodzaj: String {
        switch self {
        case .tekst: "tekst"
        case .drobny: "drobny"
        case .uwaga: "uwaga"
        case .punkt: "punkt"
        case .wielki: "wielki"
        case .kreska: "kreska"
        case .liczba: "liczba"
        case .para(let n, _, _): "para " + n
        case .pozycja(let t, _, _): "pozycja " + t
        case .przyciski: "przyciski"
        case .suwak: "suwak"
        case .licznik: "licznik"
        case .przelacznik: "przelacznik"
        case .wybor: "wybor"
        case .wykres: "wykres"
        case .slupki: "slupki"
        case .pierscien: "pierscien"
        case .obraz: "obraz"
        case .plotno: "plotno"
        }
    }
    // Same słowa mogą podejść bliżej krawędzi wyspy niż coś, co ma własny kształt.
    var slowa: Bool {
        switch self {
        case .tekst, .drobny, .uwaga, .punkt, .para, .pozycja, .kreska: true
        default: false
        }
    }
}

// Liczba dla człowieka: „1234,5” po polsku i hiszpańsku, „1,234.5” po angielsku.
func poLudzku(_ x: Double, _ miejsc: Int? = nil) -> String {
    let f = Liczydlo.f
    f.minimumFractionDigits = miejsc ?? 0; f.maximumFractionDigits = miejsc ?? 2
    let z = (x * 1e9).rounded() / 1e9
    return f.string(from: NSNumber(value: z == 0 ? 0 : z)) ?? "\(x)"
}
private enum Liczydlo { static let f: NumberFormatter = { let n = NumberFormatter(); n.numberStyle = .decimal; n.locale = Locale(identifier: wg(pl: "pl_PL", en: "en_US", es: "es_ES")); n.usesGroupingSeparator = true; return n }() }
// Po angielsku waluta stoi przed liczbą: „$100”, „-$5”. Po hiszpańsku tak samo dolar i peso, ale euro za nią.
func zJednostka(_ t: String, _ j: String) -> String {
    if !j.isEmpty, wg(pl: "", en: "$€£", es: "$").contains(j) { return t.hasPrefix("-") ? "-" + j + t.dropFirst() : j + t }
    return j.isEmpty ? t : j == "%" || j == "°" ? t + j : t + twarda + j
}
let twarda = "\u{00A0}"

// ---------- cyfry ----------

// Zmieniona liczba przewija tylko te cyfry, które są inne: rośnie, więc wjeżdżają od dołu, maleje, więc od góry. Gdy zmienia się szybciej,
// niż da się ją czytać (palec na suwaku), nic się nie przewija: po prostu jest.
struct Cyfry {
    private(set) var t = "", dawny = "", od: F = 9, spokoj: F = 9, wGore = true
    private var nowa = true
    static let trwa: F = 0.25
    mutating func na(_ nowy: String, przewin: Bool = true) {
        defer { nowa = false }
        guard nowy != t else { return }
        guard przewin else { t = nowy; return } // zegar tyka spokojnie
        if spokoj > 0.14, !nowa, !Spr.spokojnie { dawny = t; od = 0; wGore = Self.ile(nowy) >= Self.ile(t) } else { dawny = ""; od = 9 }
        t = nowy; spokoj = 0
    }
    mutating func krok(_ d: F) { od = min(9, od + d); spokoj = min(9, spokoj + d) }
    var stoi: Bool { od > Self.trwa }
    private static func ile(_ t: String) -> Double {
        let przecinek: Character = wg(pl: ",", en: ".", es: ",") // ten drugi znak dzieli tysiące
        return Double(t.filter { $0.isNumber || $0 == przecinek || $0 == "-" }.replacingOccurrences(of: ",", with: ".")) ?? 0
    }
}

extension Pedzel {
    func cyfry(_ q: Cyfry, _ x: F, _ y: F, st: F, waga: NSFont.Weight = .medium, do ile: F = 9999, _ b: Barwa = .biel(1), _ rown: Rownanie = .lewo) {
        func skr(_ t: String) -> String { ile > 9000 || szer(t, st, waga) <= ile ? t : Napisy.skroc(t, do: ile, Zlozony.pismo(st, waga)) }
        func lewa(_ z: Zlozony) -> F { rown == .lewo ? x : rown == .srodek ? x - z.szer / 2 : x - z.szer }
        let nowy = Zlozony.z(skr(q.t), st, waga, cyfry: true)
        guard !q.stoi else { znaki(nowy, lewa(nowy), y, st) { _ in b }; Pedzel.zapis?.zmienna(); return }
        let stary = Zlozony.z(skr(q.dawny), st, waga, cyfry: true), zapis = Pedzel.zapis
        Pedzel.zapis = nil // stara i nowa cyfra mijają się w jednym okienku: to jeden napis, nie dwa
        let zanik = ogr(1 - q.od / 0.08), wjazd = wejscie(q.od - (q.dawny.isEmpty ? 0 : 0.065), Cyfry.trwa - 0.065), kier: F = q.wGore ? 1 : -1, dl = st * 0.42
        // Cyfry mają równą szerokość, więc te same miejsca trafiają na siebie, licząc od strony, do której liczba jest dosunięta.
        let pary = stary.znaki.count == nowy.znaki.count && abs(stary.szer - nowy.szer) < 0.6
        let x0 = lewa(nowy), x1 = lewa(stary)
        func inne(_ X: F, _ x0: F, _ z: Zlozony) -> Bool {
            guard pary, let i = z.znaki.firstIndex(where: { X - x0 < $0.x + $0.szer }) else { return true }
            return stary.znaki[i].g != nowy.znaki[i].g
        }
        if zanik > 0.01 { znaki(stary, x1, y - kier * dl * (1 - zanik), st) { X in var k = b; k.a *= inne(X, x1, stary) ? zanik : 0; return k } }
        znaki(nowy, x0, y + kier * dl * (1 - wjazd), st) { X in var k = b; k.a *= inne(X, x0, nowy) ? wjazd : 0; return k }
        if pary { znaki(nowy, x0, y, st) { X in var k = b; k.a *= inne(X, x0, nowy) ? 0 : 1; return k } }
        Pedzel.zapis = zapis
        if !pary { odnotuj(stary, x1, y - kier * dl * (1 - zanik), st, b.a * zanik); Pedzel.zapis?.zmienna() }
        odnotuj(nowy, x0, y, st, b.a * (pary ? 1 : wjazd)); Pedzel.zapis?.zmienna()
    }
}
func szerCyfr(_ t: String, _ st: F, _ waga: NSFont.Weight = .medium) -> F { Zlozony.z(t, st, waga, cyfry: true).szer }

// ---------- jeden klocek na swoim miejscu ----------

final class Kafel {
    let klucz: String
    fileprivate(set) var k: Klocek = .kreska, e = 0, i = 0
    fileprivate(set) var x: F = 0, w: F = 0, h: F = 0, sam = true
    var y = Spr(0, Tempo.ruch), potem: F = 0, od: F = 0, znika: F = -1
    // To, co w środku się rusza.
    fileprivate var c1 = Cyfry(), c2 = Cyfry(), u = Spr(0, Tempo.ruch), v = Spr(0, Tempo.ruch), wzrost = Spr(0, Tempo.ruch)
    fileprivate(set) var suwak: Suwak?
    fileprivate var skala = Klocek.Skala(), tor = CGRect.zero, st: F = 0, obok = false, kolumn = 1
    // Punkt wykresu trzyma się swojego podpisu: dopisany dzień dosuwa resztę, zamiast rysować wszystko od nowa.
    fileprivate struct Punkt { var x = Spr(0, Tempo.ruch), y = Spr(0, 0.42, 0.72), j = Spr(0, Tempo.wchodzi), n = Spr(0, Tempo.wchodzi), c = Cyfry(), czeka: F = 0 }
    fileprivate var punkty: [Punkt] = [], co = 1, mieszcza = Spr(1, Tempo.wchodzi), rozstaw = Spr(0, Tempo.ruch), zero = Spr(0, Tempo.ruch)
    fileprivate var wyb = 0, znakX = Spr(0, Tempo.ruch), znakY = Spr(0, Tempo.ruch), podpis = Spr(0, Tempo.wchodzi)
    fileprivate var dx = Spr(0, Tempo.ruch), torX = Spr(0, Tempo.ruch) // przesunięcie w bok też jest ruchem, a nie skokiem
    fileprivate var jasnosc = Spr(0, Tempo.wchodzi), napisy: [Podmiana] = [], swiatla: [Spr] = [] // na przyciskach
    // Co było pod palcem, gdy klocek schodził: przycisk prostuje się wtedy razem z gaśnięciem, a rysunek mini aplikacji nie znika przed swoim miejscem.
    fileprivate var dotyk: [Int: (n: F, wc: F)] = [:], slad: ((Pedzel, CGRect) -> Void)?
    private var bylObok = false, odObok: F = 9, podpisNa: F? // podpis liczby przechodzi z boku pod spód albo dalej w bok
    fileprivate var uklad: Uklad?, dawny: Uklad?, zlozony = "", odTekstu: F = 9, spokoj: F = 9, pospiech = false // liczba biegnie za palcem: nie czeka, aż skończy się jej pierwsza podmiana
    private var zmiana: Zmiana?, dawnyWidac: F = 1
    private var zlozonyNa: F = 0, nowy = true
    private var nadpis: Uklad?, nadpisu = ""
    private var lamie = false { didSet { if !lamie, oldValue { uklad = nil; dawny = nil; zlozony = "" } } } // lamie: słowa nie mieszczą się w jednej linii, więc idą w dół, a nie w wielokropek

    init(_ klucz: String) { self.klucz = klucz }

    // ---- słowa ----

    private func zlam(_ t: String, _ st: F, _ odstep: F, wciecie: F = 0) -> F {
        if t != zlozony || zlozonyNa != w {
            let u = Uklad(String(t.prefix(900)), szerokosc: w - wciecie + 44 + Uklad.zapas, stopien: st, odstep: odstep)
            // Inne zdanie w tym samym miejscu: stare gaśnie, dopiero potem wchodzi nowe. W prawie takim samym zmieniają się tylko te słowa, które są inne,
            // a liczba, która biegnie za palcem, zmienia się od razu.
            if !nowy, t != zlozony, let stare = uklad, !Spr.spokojnie {
                let widac = wejscie(odTekstu - 0.08), wTrakcie = dawny != nil && odTekstu < 0.08
                zmiana = u.flatMap { Zmiana(wTrakcie ? dawny! : stare, $0, przed: odTekstu < 0.24 ? zmiana : nil) }
                if wTrakcie { pospiech = true } // nowego jeszcze nie widać, więc wystarczy, że zmienił się cel
                else if zmiana != nil, spokoj <= 0.4 { if odTekstu >= 0.24 { dawny = nil; odTekstu = 9 } else { pospiech = true } } // pierwsza podmiana dokończy wejście szybciej, już z nową liczbą
                else { dawny = stare; dawnyWidac = widac; odTekstu = 0; pospiech = false }
                spokoj = 0
            }
            uklad = u; zlozony = t; zlozonyNa = w
        }
        return (uklad?.wysokosc ?? 0) + odstep
    }

    // ---- co ma być widać i ile zajmie ----

    // Czy to dalszy ciąg tego samego. Gdy nie, stare gaśnie i nowe wchodzi na jego miejsce, zamiast podmienić się w jednej klatce.
    fileprivate func przyjmie(_ z: Klocek, _ w: F, pietrowo: Bool) -> Bool {
        guard abs(w - self.w) < 24 else { return false }
        switch (k, z) {
        case (.wykres(let a, _, _), .wykres(let b, _, _)), (.slupki(let a, _), .slupki(let b, _)): return Self.nastepcy(a.map(\.x), b.map(\.x)) != nil
        case (.obraz(let a?, _), .obraz(let b, _)): return a === b
        case (.przyciski(let a, _, _), .przyciski(let b, _, _)): return a.count == b.count
        case (.wybor(_, let a, _), .wybor(_, let b, _)): return a == b
        case (.para(_, _, let a), .para(_, _, let b)): return lamie == pietrowo && (a == nil) == (b == nil)
        default: return true
        }
    }
    // Dla każdego nowego punktu: którym był wcześniej. Nic, gdy któryś ze starych by przepadł.
    private static func nastepcy(_ stare: [String], _ nowe: [String]) -> [Int?]? {
        var j = 0
        let w = nowe.map { t -> Int? in if j < stare.count, stare[j] == t { j += 1; return j - 1 }; return nil }
        return j == stare.count ? w : nil
    }

    // Czy nazwa i wartość zmieszczą się w jednej linii. Pyta o to cały wiersz: w porównaniu obie strony układają się tak samo.
    fileprivate static func obokSiebie(_ k: Klocek, _ w: F) -> Bool { if case .para(let a, let b, _) = k { return szer(a, 15) + 14 + szerCyfr(b, 15) <= w }; return true }

    // Największe pismo, w którym liczba się mieści. Poniżej 20 punktów to już nie liczba, tylko tekst, więc dalej się skraca, zamiast maleć w kropkę.
    private static func stopien(_ t: String, _ naj: F, _ w: F) -> F {
        var st = min(naj, max(20, naj * w / max(1, szerCyfr(t, naj, .light))))
        while st > 20, szerCyfr(t, st, .light) > w { st = max(20, st - 0.5) }
        return st
    }

    fileprivate func przejmij(_ z: Klocki.Zadanie, _ x: F, _ w: F, sam: Bool, etykieta: F, trzymany: Bool, pietrowo: Bool) {
        if case .obraz(let nowy, _) = z.k, case .obraz(let stary, _) = k, nowy !== stary { jasnosc.skok(0) }
        var z = z
        if z.czeka, !nowy { // nowa treść liczy się dopiero z następnych wierszy: do tego czasu stoi stara, a nie dziura
            switch (z.k, k) {
            case (.liczba(let t, _), .liczba(let s, _)) where t.isEmpty && !s.isEmpty: z.k = k
            case (.para(let n, let t, let u), .para(_, let s, _)) where t.isEmpty && !s.isEmpty: z.k = .para(n, s, u)
            case (.tekst(let t), .tekst(let s)) where t.isEmpty && !s.isEmpty, (.drobny(let t), .drobny(let s)) where t.isEmpty && !s.isEmpty, (.uwaga(let t), .uwaga(let s)) where t.isEmpty && !s.isEmpty, (.punkt(let t), .punkt(let s)) where t.isEmpty && !s.isEmpty: z.k = k
            default: break
            }
        }
        let dawnePunkty: [String] = { switch k { case .wykres(let d, _, _), .slupki(let d, _): d.map(\.x); default: [] } }()
        if !nowy, !Spr.spokojnie { dx.x += self.x - x }
        k = z.k; e = z.e; i = z.i; self.x = x; self.w = w; self.sam = sam
        func jedz(_ s: inout Spr, _ cel: F) { if nowy { s.skok(cel) } else { s.cel = cel } }
        switch z.k {
        case .tekst(let t): h = zlam(t, 16, 21)
        case .uwaga(let t): h = zlam(t, 15, 20)
        case .drobny(let t): h = zlam(t, 13, 17)
        case .punkt(let t): h = zlam("- " + t, 16, 21)
        case .pozycja(let t, let zr, _): h = zlam(t, 16, 21, wciecie: 22); jedz(&u, zr == true ? 1 : 0)
        case .kreska: h = 1
        case .wielki(let t): c1.na(t); st = Self.stopien(t, 58, w); h = max(30, st)
        case .liczba(let l, let o):
            c1.na(l); c2.na(l.isEmpty ? "" : o) // nieznana jeszcze liczba nie ma czego podpisywać
            st = sam ? 42 : 32
            let sz = szerCyfr(l, st, .light); st = Self.stopien(l, st, w)
            let mieszcza = sam && min(sz, w) + 14 + szer(o, 15) <= w
            if mieszcza != obok, !nowy, !lamie, !o.isEmpty, !Spr.spokojnie { bylObok = obok; odObok = 0 }
            obok = mieszcza
            lamie = !o.isEmpty && !obok && szer(o, 14) > w
            h = st + (o.isEmpty || obok ? 0 : lamie ? zlam(o, 14, 18) + 3 : 21)
            // Podpis ustępuje szerszej liczbie. Gdy cyfry się przewijają, ma na to chwilę, zanim nowe będzie widać; pod palcem robi to od razu.
            // Gdy ma dalej niż jedną cyfrę, nie zdąży bez szarpnięcia: gaśnie na starym miejscu i zapala się na nowym. Po angielsku wystarczy tysiąc, bo dochodzi mu przecinek.
            let cel = min(sz, w) + 13, szersza = cel > v.x
            if nowy || szersza && (c1.stoi || c1.dawny.isEmpty) { v.skok(cel); podpisNa = nil } else if obok, cel - v.x > 30, !Spr.spokojnie {
                if podpisNa == nil { bylObok = true; odObok = 0.08 * (1 - wejscie(odObok - 0.08)) }
                podpisNa = cel
            } else { v.o = szersza ? 0.12 : 0.30; v.cel = cel; podpisNa = nil }
        case .para(let a, let v, let udzial):
            c1.na(v); lamie = pietrowo; h = 21
            if lamie {
                if nadpisu != a || nadpis == nil { nadpis = Uklad(a, szerokosc: w + 44 + Uklad.zapas, stopien: 13, odstep: 17); nadpisu = a }
                st = (nadpis?.wysokosc ?? 0) + 19; h = st + zlam(v, 15, 20)
            }
            if let udzial { h += 12; if nowy { u.skok(0) }; u.cel = ogr(udzial) }
        case .przyciski(let t, let zadane, let jasny):
            if napisy.count == t.count { for i in t.indices { napisy[i].na(t[i]); swiatla[i].cel = i == jasny ? 1 : 0 } } else { napisy = t.map { Podmiana($0) }; swiatla = t.indices.map { Spr($0 == jasny ? 1 : 0, Tempo.palec) } }
            let miejsce = { (n: Int) in (w - 8 * F(n - 1)) / F(n) }, naj = (t.map { szer($0, 14) }.max() ?? 0) + 26
            kolumn = max(1, min(8, zadane ?? min(4, t.count)))
            if zadane == nil { while kolumn > 1, miejsce(kolumn) < naj { kolumn -= 1 }; if t.count == 4, kolumn == 3 { kolumn = 2 } }
            let rzedow = F((t.count + kolumn - 1) / kolumn); h = 34 * rzedow + 8 * max(0, rzedow - 1)
        case .suwak(let s):
            skala = s
            let ile = s.krok > 0 ? Int(((s.do_ - s.od) / s.krok).rounded()) + 1 : 0, stopni = ile > 1 && ile <= 12 ? ile : nil, pozycja = ogr(F((s.v - s.od) / max(1e-9, s.do_ - s.od)))
            if suwak == nil || suwak!.stopni != stopni { let bylo = suwak; suwak = Suwak(klucz, s.nazwa, bylo?.v.x ?? pozycja, stopni) { _ in "" }; if let bylo { suwak!.v.v = bylo.v.v } }
            suwak!.opis = { [unowned self] q in napisSkali(wartosc(q)) }
            suwak!.liczy = { [unowned self] q in wartosc(q) }
            if !trzymany { suwak!.v.cel = pozycja }
            let nad = !sam || etykieta > 170
            tor = nad ? CGRect(x: x, y: s.nazwa.isEmpty ? 2 : 23, width: w, height: 30) : CGRect(x: x + (etykieta > 0 ? etykieta + 16 : 0), y: 2, width: w - (etykieta > 0 ? etykieta + 16 : 0), height: 30)
            h = tor.maxY + 2; jedz(&torX, tor.minX); c2.na(s.nazwa)
        case .licznik(let s):
            skala = s; c1.na(napisSkali(s.v)); c2.na(s.nazwa); jedz(&u, s.v <= s.od ? 1 : 0); jedz(&v, s.v >= s.do_ ? 1 : 0)
            let naPrzyciski = 80 + przestrzen; lamie = szer(s.nazwa, 14.5) > w - naPrzyciski
            h = lamie ? zlam(s.nazwa, 14.5, 19, wciecie: naPrzyciski) + 14 : 34
        case .przelacznik(let t, let v): jedz(&u, v ? 0 : 1); c2.na(t); lamie = szer(t, 15) > w - 44; h = lamie ? zlam(t, 15, 20, wciecie: 44) + 14 : 34
        case .wybor(let n, let o, let ktory):
            let trzeba = o.reduce(0) { $0 + szer($1, 13.5) + 24 } + 4, lewa = n.isEmpty ? 0 : etykieta + 16
            let nad = !n.isEmpty && (!sam || etykieta > 170 || trzeba > w - lewa)
            tor = nad ? CGRect(x: x, y: 23, width: w, height: 30) : CGRect(x: x + lewa, y: 2, width: w - lewa, height: 30)
            h = tor.maxY + 2; wyb = ktory; jedz(&torX, tor.minX); c2.na(n)
            let m = miejsca(o, tor); if m.indices.contains(ktory) { jedz(&u, m[ktory].x); jedz(&v, m[ktory].w) }
        case .wykres(let d, let j, let w0): ustawPunkty(d, j, dawnePunkty); wyb = min(max(0, d.count - 1), max(0, w0 ?? d.count - 1)); h = d.contains { !$0.x.isEmpty } ? 122 : 84
        case .slupki(let d, let j): ustawPunkty(d, j, dawnePunkty); h = 128
        case .pierscien(let q, let o): if nowy { u.skok(0) }; u.cel = ogr(q); c1.na(poLudzku(Double(ogr(q) * 100).rounded()) + "%"); c2.na(o); obok = szer(o, 15) + 66 <= w; h = 52 + (obok || o.isEmpty ? 0 : 24)
        case .obraz(let o, let opis):
            let r = wymiar(o); if let q = o?.rozmiar { let s = max(r.width / q.width, r.height / q.height); o?.naWyspie(CGSize(width: q.width * s, height: q.height * s)) }
            jedz(&v, r.width); jedz(&wzrost, r.height); h = r.height + (opis.isEmpty ? 0 : 24); c2.na(opis)
        case .plotno(let ile, _, _): h = ile
        }
        nowy = false
    }

    // Samo zdjęcie zachowuje swój kształt. Zdjęcia obok siebie są jednej wielkości i podpisy stoją w jednej linii, więc tam wypełnia swoje pole.
    private func wymiar(_ o: Zdjecie?) -> CGSize {
        guard sam else { return CGSize(width: w, height: (w * (w < 140 ? 1 : 0.68)).rounded()) }
        let r = o?.rozmiar ?? CGSize(width: 16, height: 6), s = min(w / max(1, r.width), 268 / max(1, r.height))
        return CGSize(width: (r.width * s).rounded(), height: (r.height * s).rounded())
    }
    fileprivate func wartosc(_ q: F) -> Double { Self.naKrok(skala.od + Double(ogr(q)) * (skala.do_ - skala.od), skala) }
    static func naKrok(_ v: Double, _ s: Klocek.Skala) -> Double {
        let q = min(s.do_, max(s.od, v)); return s.krok > 0 ? min(s.do_, s.od + ((q - s.od) / s.krok).rounded() * s.krok) : q
    }
    private func napisSkali(_ v: Double) -> String { zJednostka(poLudzku(v), skala.jednostka) }

    // Opcje dzielą tor między siebie: każda dostaje tyle, ile ma słów, a reszta idzie po równo.
    fileprivate func miejsca(_ o: [String], _ tor: CGRect) -> [(x: F, w: F)] {
        guard !o.isEmpty else { return [] }
        let sz = o.map { szer($0, 13.5) + 24 }, razem = sz.reduce(0, +), wolne = tor.width
        var X = tor.minX, wynik: [(x: F, w: F)] = []
        for s in sz { let q = razem > wolne ? s * wolne / razem : s + (wolne - razem) / F(o.count); wynik.append((X, q)); X += q }
        return wynik
    }

    private var podpisu: F { toSlupki ? rozstaw.cel + 32 : 120 } // skrajny słupek stoi przy brzegu, więc jego podpis może wejść najwyżej na margines
    private var toSlupki: Bool { if case .slupki = k { return true }; return false }
    private func ustawPunkty(_ d: [Klocek.Slup], _ j: String, _ dawne: [String]) {
        let n = d.count, slupki = toSlupki, dol = min(slupki ? 0 : .infinity, d.map(\.y).min() ?? 0), gora = max(slupki ? 0 : -.infinity, d.map(\.y).max() ?? 1)
        let stare = punkty, bylo = stare.isEmpty ? [] : Self.nastepcy(dawne, d.map(\.x)) ?? [], napisy = d.map { zJednostka(poLudzku(Double($0.y)), j) }
        func jedz(_ s: inout Spr, _ cel: F) { if stare.isEmpty { s.skok(cel) } else { s.cel = cel } }
        jedz(&zero, slupki && gora > dol ? -dol / (gora - dol) : 0)
        // Skrajny podpis stoi pod swoim punktem i nie wystaje. Gdy podpisy by na siebie weszły, zostaje co drugi albo co trzeci, ale wybrany zawsze.
        jedz(&rozstaw, slupki ? w / F(max(1, n)) : max(8, max(szer(d.first?.x ?? "", 12.5), szer(d.last?.x ?? "", 12.5)) / 2))
        let krok = slupki ? rozstaw.cel : (w - 2 * rozstaw.cel) / F(max(1, n - 1)); co = max(1, Int(ceil(((d.map { min(podpisu, szer($0.x, 12.5)) }.max() ?? 0) + (slupki ? 8 : 10)) / max(1, krok))))
        jedz(&mieszcza, napisy.allSatisfy { szer($0, 12.5, .semibold) + 6 <= krok } ? 1 : 0)
        var nowych = 0
        punkty = d.indices.map { i in
            var q = Punkt()
            if bylo.indices.contains(i), let s = bylo[i] { q = stare[s] }
            let X = slupki ? (F(i) + 0.5) / F(n) : n > 1 ? F(i) / F(n - 1) : 0.5, Y = gora == dol ? (dol == 0 ? 0 : 0.5) : (d[i].y - dol) / (gora - dol)
            if bylo.indices.contains(i), bylo[i] != nil { q.x.cel = X; q.y.cel = Y } else {
                q.x.skok(X); q.y.cel = Y; q.n.skok(i % co == 0 ? 1 : 0)
                if !stare.isEmpty { q.czeka = 0.16 + 0.05 * F(nowych); nowych += 1; if !slupki { q.y.skok(Y) } } // najpierw reszta się rozsuwa
            }
            q.c.na(napisy[i]); return q
        }
        if stare.isEmpty { znakX.skok(-999) }
    }

    // ---- gdzie da się kliknąć ----

    fileprivate func pola() -> [(i: Int, napis: String, pole: CGRect)] {
        switch k {
        case .pozycja(let t, _, true): return [(0, t, CGRect(x: x - 10, y: -4, width: w + 20, height: h + 8))]
        case .przyciski(let t, _, _):
            let b = (w - 8 * F(kolumn - 1)) / F(kolumn)
            return t.enumerated().map { ($0.offset, $0.element, CGRect(x: x + F($0.offset % kolumn) * (b + 8), y: F($0.offset / kolumn) * 42, width: b, height: 34)) }
        case .suwak(let s): return [(0, s.nazwa, tor)]
        case .licznik(let s): return [(0, tr("{nazwa}: mniej", ["nazwa": s.nazwa]), CGRect(x: x + w - 34 - przestrzen, y: h / 2 - 17, width: 34, height: 34)), (1, tr("{nazwa}: więcej", ["nazwa": s.nazwa]), CGRect(x: x + w - 34, y: h / 2 - 17, width: 34, height: 34))]
        case .przelacznik(let n, _): return [(0, n, CGRect(x: x, y: -2, width: w, height: h + 4))]
        case .wybor(_, let o, _): return zip(o, miejsca(o, tor)).enumerated().map { ($0.offset, $0.element.0, CGRect(x: $0.element.1.x, y: tor.minY - 2, width: $0.element.1.w, height: 34)) }
        case .plotno(_, _, let opis): return opis.map { [(0, $0, CGRect(x: x, y: 0, width: w, height: h))] } ?? []
        default: return []
        }
    }
    // Miejsce na liczbę między minusem a plusem mierzy największa z możliwych, więc przyciski nie uciekają spod palca.
    private var przestrzen: F { max(48, max(szer(napisSkali(skala.do_), 16, .semibold), szer(napisSkali(skala.od), 16, .semibold)) + 22) + 34 }

    // ---- ruch ----

    fileprivate func krok(_ d: F, trzymany: Bool, naj: Bool, mysz: CGPoint?) {
        od += d; y.krok(d); dx.krok(d); torX.krok(d); c1.krok(d); c2.krok(d); u.krok(d); v.krok(d); wzrost.krok(d); odTekstu = min(9, odTekstu + d * (pospiech ? 2.5 : 1)); spokoj = min(9, spokoj + d)
        if odTekstu > 0.2 { dawny = nil }
        if spokoj > 0.45 { zmiana = nil }
        for i in napisy.indices { napisy[i].krok(d); swiatla[i].krok(d) }
        odObok = min(9, odObok + d)
        if let x = podpisNa, odObok >= 0.08 { v.skok(x); podpisNa = nil }
        suwak?.krok(d, trzymany: trzymany, naj: naj)
        if case .obraz(let o, _) = k { jasnosc.cel = o?.obraz == nil ? 0 : 1; jasnosc.krok(d) }
        if od < 0, case .para = k { u.x = 0; u.v = 0 } // udział rusza razem ze swoim wierszem
        if od < 0, case .pierscien = k { u.x = 0; u.v = 0 }
        guard !punkty.isEmpty else { return }
        let n = punkty.count, tempo = min(0.05, 0.45 / F(n)), ile = od / tempo, gotowe = od > tempo * F(n) + 0.12, linia = !toSlupki
        rozstaw.krok(d); zero.krok(d); mieszcza.krok(d)
        var w0 = -1
        if gotowe, let mysz, mysz.y > -6, mysz.y < h + 4, mysz.x > x - 8, mysz.x < x + w + 8 { w0 = (0..<n).min { abs(X($0) - mysz.x) < abs(X($1) - mysz.x) } ?? -1 }
        var ktory = w0 >= 0 ? w0 : linia ? wyb : -1
        if ktory >= 0, punkty[ktory].czeka > 0 { ktory = min(pokazany, n - 1) } // światło przechodzi na nowy punkt, gdy on już jest
        pokazany = ktory
        for i in punkty.indices {
            punkty[i].czeka = max(0, punkty[i].czeka - d)
            let jest = ile > F(i) && punkty[i].czeka <= 0
            punkty[i].x.krok(d); punkty[i].c.krok(d); if jest { punkty[i].y.krok(d) }
            punkty[i].j.cel = !jest ? 0 : ktory < 0 ? 1 : i == ktory ? 1 : 0.34; punkty[i].j.krok(d)
            // Podpis, który wchodzi na miejsce sąsiada, czeka, aż tamten zgaśnie.
            let chce = i == ktory || i % co == 0 && (co == 1 || ktory < 0 || abs(i - ktory) >= co)
            let wolne = co == 1 || punkty[i].n.x > 0.95 || !punkty.indices.contains { $0 != i && abs($0 - i) < co && punkty[$0].n.x > max(0.12, punkty[i].n.x) }
            punkty[i].n.cel = chce && wolne ? 1 : 0; punkty[i].n.krok(d)
        }
        podpis.cel = gotowe && ktory >= 0 && (linia || mieszcza.cel < 0.5) ? 1 : 0; podpis.krok(d)
        if ktory >= 0 {
            let t = punkty[ktory].c.t, pol = szer(t, linia ? 17 : 12.5, .semibold) / 2
            znakX.cel = ogr(X(ktory, cel: true), x + pol, x + w - pol); znakY.cel = linia ? nadLinia(znakX.cel, pol + 5) - 17 : min(104 - 78 * zero.cel, 104 - 78 * punkty[ktory].y.cel) - 11
            if znakX.x < -900 || podpis.x < 0.01 { znakX.skok(znakX.cel); znakY.skok(znakY.cel); c1 = Cyfry() }
            c1.na(t); znakX.krok(d); znakY.krok(d)
        }
    }
    fileprivate var pokazany = -1
    var stoi: Bool {
        if case .obraz(let o?, _) = k, !o.gotowe { return false }
        return od > 0.6 && napisy.allSatisfy(\.stoi) && swiatla.allSatisfy(\.stoi) && jasnosc.stoi && odObok > 0.4 && y.stoi && dx.stoi && torX.stoi && c1.stoi && c2.stoi && u.stoi && v.stoi && wzrost.stoi && odTekstu > 0.4 && suwak?.stoi ?? true && podpis.stoi && znakX.stoi && znakY.stoi && rozstaw.stoi && zero.stoi && mieszcza.stoi && punkty.allSatisfy { $0.x.stoi && $0.y.stoi && $0.j.stoi && $0.n.stoi && $0.c.stoi && $0.czeka <= 0 }
    }

    // ---- wykres ----

    private func X(_ i: Int, cel: Bool = false) -> F {
        let q = cel ? punkty[i].x.cel : punkty[i].x.x, m = cel ? rozstaw.cel : rozstaw.x
        return toSlupki ? x + w * q : punkty.count > 1 ? x + m + q * (w - 2 * m) : x + w / 2
    }
    private func Y(_ i: Int, cel: Bool = false) -> F { let q = cel ? punkty[i].y.cel : punkty[i].y.x; return h > 100 ? 92 - 56 * q : 76 - 48 * q }
    // Podpis stoi nad linią na całej swojej szerokości: w dołku podnosi się ponad oba zbocza, zamiast na nich leżeć.
    private func nadLinia(_ s: F, _ pol: F) -> F {
        let n = punkty.count; guard n > 1 else { return Y(0, cel: true) }
        let X0 = X(0, cel: true), l = max(X0, s - pol), p = min(X(n - 1, cel: true), s + pol)
        func wys(_ q: F) -> F { let g = (q - X0) / (X(1, cel: true) - X0), i = min(n - 2, max(0, Int(g))); return miedzy(Y(i, cel: true), Y(i + 1, cel: true), g - F(i)) }
        return ([wys(l), wys(p)] + punkty.indices.filter { X($0, cel: true) >= l && X($0, cel: true) <= p }.map { Y($0, cel: true) }).min()!
    }

    // ---- wygląd ----

    // Rysuje od lewego górnego rogu klocka: y = 0 to jego górna krawędź.
    fileprivate func rysuj(_ p: Pedzel, _ s: Dziupla, _ n: (Int) -> F, _ wc: (Int) -> F, plotno: (Pedzel, CGRect) -> Void) {
        switch k {
        case .tekst: tekst(p, x, 10.5, .biel(0.96))
        case .uwaga: tekst(p, x, 10, Barwa(r: 1, g: 0.86, b: 0.60))
        case .drobny: tekst(p, x, 8.5, .biel(0.60))
        case .punkt: tekst(p, x, 10.5, .biel(0.96))
        case .pozycja(_, let zr, _):
            let z = ogr(u.x), g = n(0)
            if g > 0.01 { p.plyta(x - 10, -4, w + 20, h + 8, 12, .biel(0.10 * g)) }
            if zr != nil { p.swiatlo(x + 5, 10.5, 0.62 * (1 - z), 0.86); p.z { p.a *= miedzy(1, 0.8, z); p.ptaszek(x + 5, 10.5, z) } } else { p.kolo(x + 5, 11, 2.2, Barwa(r: 1, g: 0.86, b: 0.60, a: 0.95)) }
            tekst(p, x + 20, 10.5, .biel(miedzy(0.96, 0.55, z)))
        case .kreska: p.plyta(x, 0, w, 1, 0.5, .biel(0.13))
        case .wielki: p.cyfry(c1, x + w / 2, h / 2, st: st, waga: .light, do: w + 1, .biel(1), .srodek)
        case .liczba:
            p.cyfry(c1, x, st / 2, st: st, waga: .light, do: w + 1)
            func podpisz(_ obok: Bool) { if obok { p.cyfry(c2, x + v.x, st / 2 + st * 0.19, st: 15, do: w - v.cel, .biel(0.72)) } else { p.cyfry(c2, x, st + 11, st: 14, do: w, .biel(0.66)) } }
            if lamie { tekst(p, x, st + 12, .biel(0.66)) } else if odObok < 0.08 { p.z { p.a *= 1 - odObok / 0.08; podpisz(bylObok) } } else { p.z { p.a *= wejscie(odObok - 0.08); podpisz(obok) } }
        case .para(let a, let b, let udzial):
            if lamie { nadpis?.rysuj(p, x, 8.5, barwa: .biel(0.66)); tekst(p, x, st + 10, .biel(1)) } else {
                let sb = min(w * 0.72, szerCyfr(b, 15))
                p.napis(Napisy.skroc(a, do: w - sb - 14, Zlozony.pismo(15, .medium)), x, 10.5, .biel(0.66)); p.cyfry(c1, x + w, 10.5, st: 15, do: w * 0.72, .biel(1), .prawo)
            }
            if udzial != nil { // światło stoi tam, gdzie wartość: ta sama miara co na suwaku
                let X = x + w * ogr(u.x, 0, 1.02), y = h - 6
                p.plyta(x, y, w, 3, 1.5, .biel(0.14)); p.plyta(x, y, X - x, 3, 1.5, Barwa(r: 1, g: 0.93, b: 0.78, a: 0.8)); p.swiatlo(X, y + 1.5, 0.85, 0.9)
            }
        case .przyciski: for q in pola() { p.pigulka(q.pole.minX, q.pole.minY, q.pole.width, 34, q.napis, n(q.i), wc(q.i), jasna: swiatla[q.i].x, zmiana: napisy[q.i]) }
        case .suwak:
            guard let suwak else { return }
            etykieta(p, nad: tor.minY > 10); p.suwak(suwak, tor.midY, torTeraz)
        case .licznik:
            let q = pola(), mniej = q[0].pole, wiecej = q[1].pole
            if lamie { tekst(p, x, 16.5, .biel(1)) } else { p.cyfry(c2, x, 17, st: 14.5) }
            for (i, r) in [mniej, wiecej].enumerated() {
                let koniec = ogr(i == 0 ? u.x : v.x) // dalej się nie da, więc przycisk przygasa
                p.z {
                    p.przesun(r.midX, r.midY); p.skaluj(1 - 0.08 * wc(i)); p.a *= miedzy(1, 0.38, koniec)
                    p.kolo(0, 0, 15, .biel(0.14 + (1 - koniec) * (0.09 * n(i) + 0.05 * wc(i)))); p.kreska(.krem, 1.9)
                    p.c.move(to: CGPoint(x: -4.8, y: 0)); p.c.addLine(to: CGPoint(x: 4.8, y: 0)); if i == 1 { p.c.move(to: CGPoint(x: 0, y: -4.8)); p.c.addLine(to: CGPoint(x: 0, y: 4.8)) }; p.c.strokePath()
                }
            }
            p.cyfry(c1, (mniej.maxX + wiecej.minX) / 2, h / 2, st: 16, waga: .semibold, .biel(1), .srodek)
        case .przelacznik:
            if lamie { tekst(p, x, 17, .biel(1)) } else { p.cyfry(c2, x, 17, st: 15) }
            p.z { p.przesun(x + w - 14, h / 2); p.skaluj(1.7 * (1 + 0.05 * n(0)) * (1 - 0.06 * wc(0))); Oczy(wzrok: CGPoint(x: s.wx.x * 0.6, y: s.wy.x * 0.6)).oko(w: p.c, strona: -1, powieka: ogr(u.x)) }
        case .wybor(_, let o, let ktory):
            let nad = tor.minY > 10, tor = torTeraz
            etykieta(p, nad: nad)
            let m = miejsca(o, tor), rynna = Pedzel.zaokr(tor.minX, tor.minY, tor.width, tor.height, 15)
            p.z {
                p.wypelnij(rynna, .biel(0.13)); p.c.addPath(rynna); p.c.clip()
                for (i, q) in m.enumerated() where i != ktory && n(i) > 0.01 { p.plyta(q.x + 2, tor.minY + 2, q.w - 4, 26, 13, .biel(0.08 * n(i))) }
                func slowa(_ b: Barwa) { for (i, q) in m.enumerated() { p.napis(Napisy.skroc(o[i], do: q.w - 12, Zlozony.pismo(13.5, .medium)), q.x + q.w / 2, tor.midY, st: 13.5, b, .srodek); Pedzel.zapis?.naTorze() } }
                slowa(.biel(0.80))
                let kciuk = Pedzel.zaokr(u.x + 2, tor.minY + 2, v.x - 4, 26, 13)
                p.wypelnij(kciuk, .krem); let zapis = Pedzel.zapis; Pedzel.zapis = nil; p.z { p.c.addPath(kciuk); p.c.clip(); slowa(.czern(0.78)) }; Pedzel.zapis = zapis
            }
        case .wykres(let d, _, _): wykres(p, d)
        case .slupki(let d, _): slupki(p, d)
        case .pierscien(_, let o):
            let X = x + 26, q = ogr(u.x), kat = -F.pi / 2 + 2 * .pi * q
            p.kreska(.biel(0.14), 4); p.c.addArc(center: CGPoint(x: X, y: 26), radius: 22, startAngle: 0, endAngle: 2 * .pi, clockwise: false); p.c.strokePath()
            if q > 0.004 { p.kreska(Barwa(r: 1, g: 0.93, b: 0.78, a: 0.9), 4); p.c.addArc(center: CGPoint(x: X, y: 26), radius: 22, startAngle: -.pi / 2, endAngle: kat, clockwise: false); p.c.strokePath() }
            let caly = gladko((q - 0.97) / 0.03) // całość jest zrobiona: światło nie ma już dokąd iść
            p.swiatlo(X + 22 * cos(kat), 26 + 22 * sin(kat), 0.95 * (1 - caly), 0.9)
            p.z { p.a *= 1 - caly; p.cyfry(c1, X, 26, st: 13, waga: .semibold, .biel(1), .srodek) }
            if caly > 0.01 { p.z { p.przesun(X, 26); p.skaluj(1.5); p.ptaszek(0, 0, caly) } }
            if !o.isEmpty { if obok { p.cyfry(c2, x + 66, 26, st: 15, .biel(0.92)) } else { p.cyfry(c2, x, 64, st: 14, do: w, .biel(0.66)) } }
        case .obraz(let o, let opis):
            let a = CGRect(x: sam ? x + (w - v.x) / 2 : x, y: 0, width: v.x, height: wzrost.x)
            p.z {
                p.c.addPath(Pedzel.zaokr(a.minX, a.minY, a.width, a.height, 12)); p.c.clip()
                let j = ogr(jasnosc.x)
                if j < 1 { p.plyta(a.minX, a.minY, a.width, a.height, 0, .biel(0.08)) }
                if let ob = o?.obraz {
                    var s = max(a.width / CGFloat(max(1, ob.width)), a.height / CGFloat(max(1, ob.height))); if abs(s - 0.5) < 0.004 { s = 0.5 } // stoi: punkt zdjęcia to punkt ekranu
                    let sz = CGFloat(ob.width) * s, wy = CGFloat(ob.height) * s
                    p.a *= j; p.obraz(ob, CGRect(x: a.midX - sz / 2, y: a.midY - wy / 2, width: sz, height: wy))
                }
            }
            if !opis.isEmpty { p.cyfry(c2, sam ? x + w / 2 : x, wzrost.x + 14, st: 13, do: w, .biel(0.66), sam ? .srodek : .lewo) }
        case .plotno(let ile, _, _): plotno(p, CGRect(x: x, y: 0, width: w, height: ile))
        }
    }

    private var torTeraz: CGRect { CGRect(x: torX.x, y: tor.minY, width: tor.maxX - torX.x, height: tor.height) }
    private func etykieta(_ p: Pedzel, nad: Bool) { p.cyfry(c2, x, nad ? 9 : tor.midY, st: 14.5, do: nad ? w : 170) }

    // Wiersze tekstu dochodzą po kolei same, więc nie potrzebują wspólnego wejścia.
    fileprivate var wchodziSam: Bool { switch k { case .tekst, .uwaga, .drobny, .punkt: true; default: false } }
    private func tekst(_ p: Pedzel, _ x: F, _ y: F, _ b: Barwa) {
        if let zmiana, odTekstu < Zmiana.trwa { zmiana.rysuj(p, x, y, odTekstu, b); return }
        if let dawny, odTekstu < 0.11 { p.z { p.a *= dawnyWidac * (1 - odTekstu / 0.11); dawny.rysuj(p, x, y - 4 * odTekstu / 0.11, barwa: b) } }
        uklad?.rysuj(p, x, y, od: min(wchodziSam ? od : 9, odTekstu >= 9 ? 9 : odTekstu - 0.08), barwa: b, swieze: zmiana?.nowe ?? [])
    }

    private func wykres(_ p: Pedzel, _ d: [Klocek.Slup]) {
        let n = d.count; guard punkty.count == n, n > 1 else { return }
        let duzo = n > 24, linia = Barwa(r: 1, g: 0.925, b: 0.784, a: duzo ? 0.55 : 0.30)
        for i in 1..<n {
            let al = min(ogr(punkty[i].j.x * 3), ogr(punkty[i - 1].j.x * 3)); if al < 0.01 { continue }
            var b = linia; b.a *= al; p.kreska(b, duzo ? 1.6 : 1.3); p.c.move(to: CGPoint(x: X(i - 1), y: Y(i - 1))); p.c.addLine(to: CGPoint(x: X(i), y: Y(i))); p.c.strokePath()
        }
        for i in 0..<n { if !duzo || i == pokazany { p.swiatlo(X(i), Y(i), ogr(punkty[i].j.x), 1) }; podpisz(p, i, d[i].x, 114, 1) }
        znak(p, 17)
    }
    private func podpisz(_ p: Pedzel, _ i: Int, _ t: String, _ y: F, _ jasno: F) {
        let q = punkty[i], a = q.n.x * ogr(q.j.x * 3) * miedzy(0.55, 1, ogr((q.j.x - 0.34) * 1.5)); if t.isEmpty || a < 0.01 { return }
        p.z { p.a *= a; p.napis(szer(t, 12.5) > podpisu ? Napisy.skroc(t, do: podpisu, Zlozony.pismo(12.5, .medium)) : t, X(i), y, st: 12.5, .biel(jasno), .srodek) }
    }
    private func znak(_ p: Pedzel, _ st: F) { if podpis.x > 0.01 { p.z { p.a *= podpis.x; p.cyfry(c1, znakX.x, znakY.x, st: st, waga: .semibold, .biel(1), .srodek) } } }

    private func slupki(_ p: Pedzel, _ d: [Klocek.Slup]) {
        let n = d.count; guard punkty.count == n, n > 0 else { return }
        let sz = min(40, rozstaw.x * 0.62), zero = 104 - 78 * zero.x
        for i in 0..<n {
            let q = punkty[i], a = ogr(q.j.x), y1 = 104 - 78 * q.y.x, g = min(zero, y1), ws = max(3, abs(zero - y1)), X = X(i)
            if a < 0.01 { continue }
            p.plyta(X - sz / 2, g, sz, ws, min(8, sz / 2), Barwa(r: 1, g: 0.976, b: 0.91, a: 0.92 * a))
            if mieszcza.x > 0.01 { p.z { p.a *= a * mieszcza.x; let pol = szer(q.c.t, 12.5, .semibold) / 2; p.cyfry(q.c, ogr(X, x + pol, x + w - pol), g - 11, st: 12.5, waga: .semibold, .biel(1), .srodek) } }
            podpisz(p, i, d[i].x, 119, 0.86)
        }
        znak(p, 12.5)
    }
}

// ---------- cały zestaw ----------

final class Klocki {
    struct Zadanie { var k: Klocek; var e = 0, i = 0, klucz: String? = nil, czeka = false } // e, i: po czym poznaje go właściciel; czeka: pusty, bo wartość dopiero przyjdzie
    struct Pole { let nr: Int, kafel: Kafel, i: Int, napis: String, pole: CGRect }
    enum Dotyk { case klik(Int), ciagnie(Double), puscil(Double), plotno(F, F, String) }

    static let najwyzej: F = 470
    var po: (Kafel, Dotyk, Dziupla) -> Void = { _, _, _ in }
    var plotno: (Pedzel, CGRect) -> Void = { _, _ in }
    var zdejmijPlotno: () -> (Pedzel, CGRect) -> Void = { { _, _ in } } // ostatni rysunek, zanim program zacznie następny
    private(set) var kafle: [Kafel] = [], schodza: [Kafel] = [], pola: [Pole] = []
    private(set) var dol: F = 40, zapas: F = 14, nieZmiescilo = 0
    private var ustapia: F = 0, dolPotem: F = 40 // tyle jeszcze gaśnie to, co odchodzi: dopiero potem reszta wjeżdża na jego miejsce
    private(set) var naj: [Spr] = [], wc: [Spr] = []
    private(set) var trzymany: Kafel?
    private var numery: [String: Int] = [:], L: F = 0, R: F = 0, ruszyl = false

    // ---- układ ----

    // Dwa wiersze tego samego rodzaju stoją bliżej niż dwie różne rzeczy: grupę widać po odstępie, nie po ramce.
    private static func odstep(_ a: Klocek, _ b: Klocek) -> F {
        switch (a, b) {
        case (.punkt, .punkt): 3
        case (_, .drobny): 5
        case (.tekst, .punkt): 6
        case (.para, .para), (.suwak, .suwak), (.licznik, .licznik), (.przelacznik, .przelacznik), (.przyciski, .przyciski): 9
        case (.suwak, .licznik), (.licznik, .suwak), (.suwak, .wybor), (.wybor, .suwak), (.licznik, .wybor), (.wybor, .licznik), (.wybor, .wybor): 9
        case (.pozycja, .pozycja): 10
        default: 13
        }
    }
    // Kilka klocków w wierszu dzieli się miejscem po równo, a rzecz, która ma własny rozmiar (pierścień, przycisk przy zdaniu), bierze tylko swoje.
    private static func kolumny(_ w: [Zadanie], _ szerokosc: F) -> [(x: F, w: F)] {
        guard w.count > 1 else { return [(0, szerokosc)] }
        let odst: F = 18, slowny = w.contains { $0.k.slowa || { if case .liczba = $0.k { return true }; return false }($0) }
        let swoje = w.map { z -> F? in
            switch z.k {
            case .pierscien(_, let o): return o.isEmpty ? 52 : nil
            case .przyciski(let t, _, _): return slowny ? min(szerokosc * 0.6, t.reduce(0) { $0 + szer($1, 14) + 28 } + 8 * F(t.count - 1)) : nil
            case .przelacznik(let n, _): return n.isEmpty ? 34 : nil
            default: return nil
            }
        }
        let reszta = szerokosc - swoje.compactMap { $0 }.reduce(0, +) - odst * F(w.count - 1), ile = F(swoje.filter { $0 == nil }.count)
        var x: F = 0
        return swoje.map { s in let b = s ?? max(40, reszta / max(1, ile)); defer { x += b + odst }; return (x, b) }
    }

    func uloz(_ zadane: [[Zadanie]], _ L: F, _ R: F, gora: F) {
        let wiersze = zadane.map { $0.map { z in var z = z; z.k = z.k.wMiare; return z } }
        self.L = L; self.R = R
        let dawne = Dictionary(kafle.map { ($0.klucz, $0) }) { a, _ in a }, pierwszy = kafle.isEmpty
        // Wszystkie suwaki zaczynają się w tym samym miejscu, więc da się je porównać jednym spojrzeniem.
        let etykieta = wiersze.filter { $0.count == 1 }.compactMap { w -> F? in
            switch w[0].k { case .suwak(let s): szer(s.nazwa, 14.5); case .wybor(let n, _, _): szer(n, 14.5); default: nil }
        }.filter { $0 <= 170 }.max() ?? 0
        var bylo: [String: Int] = [:], nowe: [Kafel] = [], y = gora, poprzedni: Klocek?, swieze = 0
        let klucze = wiersze.map { $0.map { z -> String in let r = z.klucz ?? z.k.rodzaj; defer { bylo[r, default: 0] += 1 }; return r + "#\(bylo[r, default: 0])" } }
        let mijaja = mijajace(Array(klucze.joined()))
        nieZmiescilo = 0
        for (w, kl) in zip(wiersze, klucze) where !w.isEmpty {
            let kol = Self.kolumny(w, R - L)
            var rzad: [(q: Kafel, swiezy: Bool)] = [], h: F = 0
            let pietrowo = !zip(w, kol).allSatisfy { Kafel.obokSiebie($0.k, $1.w) }
            // To samo obok siebie stoi w jednej linii, choćby jeden podpis miał dwa wiersze: miary od dołu, liczby i słowa od góry. Różne rzeczy łączy środek.
            let rowno: F = w.allSatisfy { if case .para(_, _, .some) = $0.k { return true }; return false } ? 1 : w.allSatisfy { if case .liczba = $0.k { return true }; return $0.k.slowa } ? 0 : 0.5
            for (n, z) in w.enumerated() {
                let klucz = kl[n], dawny = dawne[klucz].flatMap { $0 === trzymany || !mijaja.contains(klucz) && $0.przyjmie(z.k, kol[n].w, pietrowo: pietrowo) ? $0 : nil }, q = dawny ?? Kafel(klucz)
                q.przejmij(z, L + kol[n].x, kol[n].w, sam: w.count == 1, etykieta: { if case .wybor(let n, _, _) = z.k, szer(n, 14.5) > 170 { return 999 }; if case .suwak(let s) = z.k, szer(s.nazwa, 14.5) > 170 { return 999 }; return etykieta }(), trzymany: q === trzymany, pietrowo: pietrowo)
                rzad.append((q, dawny == nil)); h = max(h, q.h)
            }
            let odst = poprzedni.map { Self.odstep($0, w[0].k) } ?? 0
            if y + odst + h + 18 > Self.najwyzej { nieZmiescilo += 1; continue }
            y += odst
            for (q, swiezy) in rzad {
                let cel = y + (h - q.h) * rowno
                if swiezy { q.y.skok(cel); q.od = -Tempo.rzad * F(swieze) - (pierwszy ? 0 : Tempo.poZejsciu) }
                q.potem = cel; nowe.append(q)
            }
            if rzad.contains(where: { $0.swiezy }) { swieze += 1 }
            y += h; poprzedni = w[w.count - 1].k
        }
        for q in kafle where !nowe.contains(where: { $0 === q }) && q.od > 0 && !Spr.spokojnie {
            q.znika = 0; schodza.append(q); ustapia = Tempo.poZejsciu
            for (i, _, _) in q.pola() { if let n = numery[q.klucz + ":\(i)"] { q.dotyk[i] = (naj[n].x, wc[n].x) } }
            if case .plotno = q.k { q.slad = zdejmijPlotno() }
        }
        kafle = nowe; dolPotem = y; zapas = poprzedni?.slowa ?? true ? 14 : 19
        // To, co ma się zsunąć niżej, robi miejsce od razu. W górę jedzie się dopiero na puste, a nowe czeka, aż tamto przejedzie.
        if ustapia > 0, kafle.contains(where: { $0.od > 0 && $0.potem < $0.y.cel - 2 }) { for q in kafle where q.od <= -Tempo.poZejsciu + 0.001 { q.od -= 0.12 } }
        przesun()
        ponumeruj()
        if let t = trzymany, !kafle.contains(where: { $0 === t }) { trzymany = nil }
    }

    // Co zmieniło kolejność, nie przejeżdża przez resztę, tylko gaśnie w starym miejscu i wchodzi w nowym. Na miejscu zostaje najdłuższy ciąg, którego kolejność się nie zmieniła.
    private func mijajace(_ nowe: [String]) -> Set<String> {
        let miejsce = Dictionary(kafle.enumerated().map { ($1.klucz, $0) }) { a, _ in a }, ciag = nowe.compactMap { miejsce[$0] }
        guard zip(ciag, ciag.dropFirst()).contains(where: { $0 > $1 }) else { return [] }
        var dl = [Int](repeating: 1, count: ciag.count), skad = [Int](repeating: -1, count: ciag.count)
        for i in ciag.indices { for j in 0..<i where ciag[j] < ciag[i] && dl[j] >= dl[i] { dl[i] = dl[j] + 1; skad[i] = j } }
        var i = dl.indices.max { dl[$0] < dl[$1] }!, zostaje = Set<Int>()
        while i >= 0 { zostaje.insert(ciag[i]); i = skad[i] }
        return Set(nowe.filter { miejsce[$0].map { !zostaje.contains($0) } ?? false })
    }

    private func przesun() {
        for q in kafle where ustapia <= 0 || q.potem > q.y.cel || q.od <= 0 { q.y.cel = q.potem }
        if ustapia <= 0 || dolPotem > dol { dol = dolPotem }
    }

    // Numer należy do rzeczy, a nie do miejsca: przycisk, który zsunął się niżej, nie traci palca, który go trzyma.
    private func ponumeruj() {
        let wszystkie = kafle.flatMap { q in q.pola().map { (q, $0) } }, klucze = wszystkie.map { $0.0.klucz + ":\($0.1.i)" }
        var nowe: [String: Int] = [:]
        for k in klucze { if let n = numery[k] { nowe[k] = n } }
        let zajete = Set(numery.values)
        var wolny = 0
        for k in klucze where nowe[k] == nil { while zajete.contains(wolny) || nowe.values.contains(wolny) { wolny += 1 }; nowe[k] = wolny; wolny += 1 }
        numery = nowe
        pola = zip(wszystkie, klucze).map { Pole(nr: nowe[$1]!, kafel: $0.0, i: $0.1.i, napis: $0.1.napis, pole: $0.1.pole.offsetBy(dx: 0, dy: $0.0.potem)) }
        let ile = (pola.map(\.nr).max() ?? -1) + 1
        while naj.count < ile { naj.append(Spr(0, Tempo.palec)); wc.append(Spr(0, Tempo.nacisk)) }
    }

    // ---- palec ----

    func pole(_ nr: Int) -> Pole? { pola.first { $0.nr == nr } }
    func nacisk(_ nr: Int, _ x: F, _ y: F, _ s: Dziupla) {
        guard let q = pole(nr) else { return }
        switch q.kafel.k {
        case .suwak: trzymany = q.kafel; q.kafel.suwak!.chwyc(); ruszyl = false; ciag(nr, x, y, s)
        case .plotno: po(q.kafel, .plotno(x - q.pole.minX, y - q.pole.minY, "dol"), s)
        default: break
        }
    }
    func ciag(_ nr: Int, _ x: F, _ y: F, _ s: Dziupla) {
        guard let q = pole(nr) else { return }
        if case .plotno = q.kafel.k { po(q.kafel, .plotno(x - q.pole.minX, y - q.pole.minY, "ruch"), s); return }
        guard q.kafel === trzymany, var w = q.kafel.suwak else { return }
        if w.ciagnij(x, q.pole) { s.gra(.stuk, 0, 0); s.stuknij() }
        let v = w.liczy(w.stopni == nil ? w.v.cel : (w.v.cel * F(w.stopni! - 1)).rounded() / F(w.stopni! - 1)), nowa = v != q.kafel.skala.v
        q.kafel.suwak = w
        if nowa { ruszyl = true; po(q.kafel, .ciagnie(v), s) } // liczby idą za palcem
    }
    func pusc(_ nr: Int, _ x: F, _ y: F, _ s: Dziupla) {
        let t = trzymany; trzymany = nil
        if let t { t.suwak?.pusc(); if ruszyl { po(t, .puscil(t.skala.v), s) }; return }
        guard let q = pole(nr) else { return }
        if case .plotno = q.kafel.k { po(q.kafel, .plotno(x - q.pole.minX, y - q.pole.minY, "gora"), s) }
    }
    func klik(_ nr: Int, _ s: Dziupla) {
        guard let q = pole(nr) else { return }
        switch q.kafel.k {
        case .suwak, .plotno: break
        case .licznik(let sk):
            let krok = sk.krok > 0 ? sk.krok : 1, v = Kafel.naKrok(sk.v + (q.i == 0 ? -krok : krok), sk)
            if v != sk.v { po(q.kafel, .puscil(v), s) }
        case .pozycja(_, let zr, _): if zr == false { s.gra(.ptaszek, 0, 0) }; po(q.kafel, .klik(q.i), s)
        default: po(q.kafel, .klik(q.i), s)
        }
    }

    // ---- ruch ----

    func krok(_ d: F, _ s: Dziupla) {
        let pod: Pole? = s.jest ? { if case .widget(let n)? = s.co(s.mysz.x, s.mysz.y) { return pole(n) }; return nil }() : nil
        for i in naj.indices { naj[i].cel = pod?.nr == i ? 1 : 0; wc[i].cel = s.wcis && s.trzymana == .widget(i) ? 1 : 0; naj[i].krok(d); wc[i].krok(d) }
        for q in kafle { q.krok(d, trzymany: q === trzymany, naj: pod?.kafel === q, mysz: s.jest ? CGPoint(x: s.mysz.x, y: s.mysz.y - s.dy - q.y.x) : nil) }
        if !schodza.isEmpty { for q in schodza { q.znika += d }; schodza.removeAll { $0.znika >= Tempo.zejscie } }
        if ustapia > 0 { ustapia -= d; if ustapia <= 0 { przesun() } }
    }
    var stoi: Bool { trzymany == nil && schodza.isEmpty && ustapia <= 0 && naj.allSatisfy(\.stoi) && wc.allSatisfy(\.stoi) && kafle.allSatisfy(\.stoi) }

    // ---- wygląd ----

    func rysuj(_ p: Pedzel, _ s: Dziupla) {
        for q in schodza { let a = ogr(1 - q.znika / Tempo.zejscie); p.z { p.a *= a; p.przesun(q.dx.x, q.y.x - 5 * (1 - a)); q.rysuj(p, s, { (q.dotyk[$0]?.n ?? 0) * a }, { (q.dotyk[$0]?.wc ?? 0) * a }, plotno: q.slad ?? { _, _ in }) } }
        for q in kafle {
            let u = q.wchodziSam ? (q.od > -0.01 ? 1 : 0) : wejscie(q.od)
            if u < 0.01 { continue }
            let nr = { (i: Int) in self.numery[q.klucz + ":\(i)"] ?? -1 }
            p.z { p.a *= u; p.przesun(q.dx.x, q.y.x + Tempo.skok * (1 - u)); q.rysuj(p, s, { let n = nr($0); return n >= 0 ? self.naj[n].x : 0 }, { let n = nr($0); return n >= 0 ? self.wc[n].x : 0 }, plotno: plotno) }
        }
    }

    // Dokąd naprawdę sięga to, co już widać: światło, które pisze, nie może usiąść na przycisku, który dopiero zjeżdża niżej.
    var widacDo: F { kafle.reduce(0) { $1.od > 0.03 ? max($0, $1.y.x + $1.h) : $0 } }

    // Dla czytnika ekranu.
    var opis: String {
        kafle.compactMap { q -> String? in
            switch q.k {
            case .tekst(let t), .drobny(let t), .uwaga(let t), .punkt(let t), .wielki(let t): return t.replacingOccurrences(of: "**", with: "")
            case .liczba(let a, let b), .para(let a, let b, _): return a + (b.isEmpty ? "" : ": " + b)
            case .pozycja(let t, let z, _): return t + (z == true ? ", " + tr("zrobione") : "")
            case .suwak(let s), .licznik(let s): return s.nazwa + ": " + zJednostka(poLudzku(s.v), s.jednostka)
            case .przelacznik(let t, let v): return t + ", " + (v ? tr("włączone") : tr("wyłączone"))
            case .wybor(let t, let o, let n): return (t.isEmpty ? "" : t + ": ") + (o.indices.contains(n) ? o[n] : "")
            case .wykres(let d, let j, _), .slupki(let d, let j): return d.map { $0.x + ": " + zJednostka(poLudzku(Double($0.y)), j) }.joined(separator: ", ")
            case .pierscien(let v, let t): return (t.isEmpty ? "" : t + ": ") + poLudzku(Double(v * 100).rounded()) + "%"
            case .obraz(_, let t): return t
            default: return nil
            }
        }.filter { !$0.isEmpty }.joined(separator: ". ")
    }
}
