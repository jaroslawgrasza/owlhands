// Z czego zrobiony jest notch: jedno tempo na jeden rodzaj ruchu, jedna bryła wyspy, pismo i światło świetlika.
// Wszystko liczy się krokami czasu, które podaje ten, kto rysuje, więc każdą klatkę da się policzyć i obejrzeć bez okna.

import AppKit
import CoreText

typealias F = CGFloat

func ogr(_ x: F, _ a: F = 0, _ b: F = 1) -> F { min(b, max(a, x)) }

func miedzy(_ a: CGFloat, _ b: CGFloat, _ t: CGFloat) -> CGFloat { a + (b - a) * t }

// ---------- tempo ----------

// Rzeczy, które robią to samo, ruszają się tak samo. Wtedy całość jest jedną maszyną, a nie zbiorem efektów, z których każdy ma własny czas.
enum Tempo {
    typealias T = (o: F, t: F)                                      // okres i tłumienie sprężyny
    static let rosnie: T = (0.42, 0.82), maleje: T = (0.34, 1)      // cała wyspa: otwiera się żywo, zamyka szybciej i bez odbicia
    static let ruch: T = (0.36, 0.88)                               // rzecz zmienia miejsce
    static let wchodzi: T = (0.24, 1), schodzi: T = (0.15, 1)       // jasność
    static let palec: T = (0.18, 1), nacisk: T = (0.18, 0.7)        // rozjaśnienie pod kursorem i ugięcie pod palcem
    static let zejscie: F = 0.13, poZejsciu: F = 0.11               // tyle gaśnie obrazek tego, co zeszło, i po tylu wchodzi nowe
    static let wiersz: F = 0.24, rzad: F = 0.032                    // tyle wchodzi jeden wiersz i co tyle rusza następny
    static let skok: F = 6                                          // z tylu punktów wchodzi
}

// Wejście: rusza od razu i miękko staje.
func wejscie(_ t: F, _ trwa: F = Tempo.wiersz) -> F { if Spr.spokojnie || t >= trwa { return 1 }; if t <= 0 { return 0 }; let u = 1 - t / trwa; return 1 - u * u * u }

// ---------- ruch ----------

// Nowy cel przejmuje ruch tam, gdzie rzecz właśnie jest, więc nic nie szarpie.
struct Spr {
    static var spokojnie = false // w Ustawieniach systemowych ktoś ograniczył ruch: rzeczy są od razu na miejscu
    var x: F, v: F = 0, cel: F
    var o: F, t: F // okres i tłumienie

    init(_ x: F, _ okres: F = 0.38, _ tlumienie: F = 0.86) { self.x = x; cel = x; o = okres; t = tlumienie }

    init(_ x: F, _ tempo: Tempo.T) { self.init(x, tempo.o, tempo.t) }

    mutating func tempo(_ nowe: Tempo.T) { o = nowe.o; t = nowe.t }
    mutating func krok(_ d: F) {
        if Spr.spokojnie { x = cel; v = 0; return }
        if x == cel, v == 0 { return }
        let w = 2 * .pi / o
        v += (-w * w * (x - cel) - 2 * t * w * v) * d
        x += v * d
        if abs(x - cel) < 0.002, abs(v) < 0.02 { x = cel; v = 0 }
    }
    mutating func skok(_ n: F) { x = n; cel = n; v = 0 }
    var stoi: Bool { x == cel && v == 0 }
}

// Słowo i taśma ze zdaniem mają nieraz daleko. Sprężyna zrywa się wtedy z miejsca, więc ich cel sam dojeżdża tam, gdzie trzeba: ruszają od zera i tak samo stają.
struct Jazda {
    private var s: Spr
    var cel: F

    init(_ x: F, _ okres: F) { s = Spr(x, okres, 1); cel = x }
    var x: F { s.x }
    var stoi: Bool { s.stoi && s.cel == cel }
    mutating func skok(_ n: F) { s.skok(n); cel = n }
    mutating func obok(_ o: F) { s.skok(cel + o) } // staje kawałek przed swoim miejscem i zaraz do niego dojedzie
    // Dalsza droga trwa dłużej, więc rusza z miejsca tak samo łagodnie jak krótka.
    mutating func wCzasie(_ okres: F, droga: F) { s.o = okres * max(1, (abs(cel - s.x) / droga).squareRoot()) }
    mutating func krok(_ d: F) {
        if Spr.spokojnie { s.skok(cel); return }
        if s.cel != cel { s.cel += (cel - s.cel) * min(1, 2 * .pi / s.o * d); if abs(cel - s.cel) < 0.05 { s.cel = cel } }
        s.krok(d)
    }
}

// Wyspa jest jedną bryłą: całą dolną krawędź prowadzi jedna sprężyna. Środek wyprzedza rogi tylko tyle, ile wynika z pędu, i najwyżej o parę
// punktów: widać, że wypływa z notcha, ale nie obwisa. Osobne sprężyny dla środka i brzegów robiły z niej worek na 60 punktów.
struct Plyn {
    static let luz: F = 7
    private(set) var h: Spr, ug = Spr(0, 0.30, 0.72)

    init(_ h: F) { self.h = Spr(h, Tempo.rosnie) }
    var cel: F { h.cel }
    var stoi: Bool { h.stoi && ug.stoi }

    mutating func krok(_ d: F, _ nowy: F, _ tempo: Tempo.T = Tempo.rosnie) {
        h.tempo(tempo); h.cel = nowy; h.krok(d)
        ug.cel = min(Self.luz, abs(h.v) * 0.011); ug.krok(d)
        if h.stoi, abs(ug.x) < 0.03, abs(ug.v) < 0.6 { ug.skok(0) }
    }
    // Coś wpadło do środka: krawędź ugina się i wraca.
    mutating func plusk(_ sila: F) { ug.v += sila }
    // Wysokość w miejscu u, od -1 przy lewym brzegu do 1 przy prawym.
    func w(_ u: F) -> F { let c = cos(ogr(u, -1, 1) * .pi / 2); return h.x + ug.x * (c * c - 0.4) }
}

// ---------- kształt wyspy ----------

enum Ksztalt {
    static let bark: F = 7

    static func obrys(_ W: F, _ plyn: Plyn, _ r: F) -> CGPath {
        let h = W / 2, Y = { (x: F) in plyn.w(x / h) }
        let rr = max(2, min(r, (min(Y(-h), Y(h)) - bark) / 2)), N = 9, e: F = 2 / 2.45
        var ps: [CGPoint] = []
        for k in 0...N {
            let q = F(k) / F(N) * .pi / 2, x = -h + rr - rr * pow(cos(q), e)
            ps.append(CGPoint(x: x, y: Y(x) - rr + rr * pow(sin(q), e)))
        }
        for k in 1..<44 { let x = miedzy(-h + rr, h - rr, F(k) / 44); ps.append(CGPoint(x: x, y: Y(x))) }
        for k in stride(from: N, through: 0, by: -1) {
            let q = F(k) / F(N) * .pi / 2, x = h - rr + rr * pow(cos(q), e)
            ps.append(CGPoint(x: x, y: Y(x) - rr + rr * pow(sin(q), e)))
        }
        let p = CGMutablePath()
        p.move(to: CGPoint(x: -h - bark, y: -1)); p.addLine(to: CGPoint(x: -h - bark, y: 0))
        p.addQuadCurve(to: CGPoint(x: -h, y: bark), control: CGPoint(x: -h, y: 0))
        p.addLine(to: ps[0])
        for i in 1..<(ps.count - 1) {
            let a = ps[i], b = ps[i + 1]
            p.addQuadCurve(to: CGPoint(x: (a.x + b.x) / 2, y: (a.y + b.y) / 2), control: a)
        }
        p.addLine(to: ps[ps.count - 1]); p.addLine(to: CGPoint(x: h, y: bark))
        p.addQuadCurve(to: CGPoint(x: h + bark, y: 0), control: CGPoint(x: h, y: 0))
        p.addLine(to: CGPoint(x: h + bark, y: -1)); p.closeSubpath()
        return p
    }

    // Sam notch: górne rogi leżą poza ekranem.
    // Rogi należą do wysokości, a nie do osobnego zegara: w połowie drogi są w połowie zaokrąglone.
    static func rog(_ h: F) -> F { 11 + 13 * gladko((h - 32) / 40) + 4 * gladko((h - 200) / 150) }
    static func notch(_ s: CGSize) -> CGPath {
        CGPath(roundedRect: CGRect(x: -s.width / 2, y: -12, width: s.width, height: s.height + 12), cornerWidth: 11, cornerHeight: 11, transform: nil)
    }
}

// ---------- pismo ----------

struct Barwa {
    var r: F, g: F, b: F, a: F = 1
    static let krem = Barwa(r: 1, g: 0.976, b: 0.91)
    static let zar = Barwa(r: 1, g: 0.85, b: 0.55)     // słowo, na które pada światło
    static func biel(_ a: F) -> Barwa { Barwa(r: 1, g: 1, b: 1, a: a) }
    static func czern(_ a: F) -> Barwa { Barwa(r: 0, g: 0, b: 0, a: a) }
}

// Raz złożony napis zostaje w pamięci: w klatce rysuje się już tylko gotowe znaki.
struct Zlozony {
    struct Znak { let g: CGGlyph, x: F, szer: F, f: CTFont, kolorowy: Bool }
    let znaki: [Znak], szer: F, tekst: String

    private static var gotowe: [String: Zlozony] = [:]
    static func pismo(_ st: F, _ waga: NSFont.Weight) -> NSFont { .systemFont(ofSize: st, weight: waga) }

    static func z(_ t: String, _ st: F, _ waga: NSFont.Weight = .medium, cyfry: Bool = false) -> Zlozony {
        let klucz = "\(st)|\(waga.rawValue)|\(cyfry)|\(t)"
        if let jest = gotowe[klucz] { return jest }
        if gotowe.count > 400 { gotowe.removeAll(keepingCapacity: true) }
        let font = cyfry ? NSFont.monospacedDigitSystemFont(ofSize: st, weight: waga) : pismo(st, waga)
        let linia = CTLineCreateWithAttributedString(NSAttributedString(string: t, attributes: [.font: font]))
        var znaki: [Znak] = []
        for run in CTLineGetGlyphRuns(linia) as! [CTRun] {
            let n = CTRunGetGlyphCount(run)
            var g = [CGGlyph](repeating: 0, count: n), p = [CGPoint](repeating: .zero, count: n), s = [CGSize](repeating: .zero, count: n)
            CTRunGetGlyphs(run, CFRange(), &g); CTRunGetPositions(run, CFRange(), &p); CTRunGetAdvances(run, CFRange(), &s)
            let f = (CTRunGetAttributes(run) as NSDictionary)[kCTFontAttributeName as String] as! CTFont
            let kolorowy = CTFontGetSymbolicTraits(f).contains(.traitColorGlyphs)
            for i in 0..<n { znaki.append(Znak(g: g[i], x: p[i].x, szer: s[i].width, f: f, kolorowy: kolorowy)) }
        }
        let w = Zlozony(znaki: znaki, szer: F(CTLineGetTypographicBounds(linia, nil, nil, nil)), tekst: t)
        gotowe[klucz] = w
        return w
    }
}

enum Rownanie { case lewo, srodek, prawo }

// ---------- rysunek ----------

// CoreGraphics trzyma jedną przezroczystość zamiast mnożyć kolejne, więc mnoży ją ten pędzel.
// Do prób: co i gdzie naprawdę wyszło spod pędzla. Dzięki temu sprawdzian widzi, że dwa napisy leżą na sobie albo że któryś wystaje poza wyspę.
final class Zapis {
    struct Napis { var t: String, pole: CGRect, a: F, zmienna = false, ruchoma = false, swieza = false, naTorze = false, ucieta = false } // ucieta: wyjeżdża za brzeg swojego okienka
    struct Znak { let t: String, pole: CGRect, a: F } // to, co nie ma liter: głos, światło, księżyc minutnika, przycisk, oczy
    var napisy: [Napis] = [], znaki: [Znak] = []
    func ruchoma() { if !napisy.isEmpty { napisy[napisy.count - 1].ruchoma = true } }  // jedzie za palcem, więc wolno jej skakać
    func naTorze() { if !napisy.isEmpty { napisy[napisy.count - 1].naTorze = true } }  // pod nim przejeżdża jasny kciuk wyboru, więc tło ma prawo zmienić się szybko
    func swieza() { if !napisy.isEmpty { napisy[napisy.count - 1].swieza = true } }    // słowo, które w tej klatce stanęło na miejscu innego
    func zmienna() { if !napisy.isEmpty { napisy[napisy.count - 1].zmienna = true } } // liczba, która ma prawo zmienić się w miejscu
    fileprivate func zaslon(_ m: CGAffineTransform, _ od: F, _ do_: F, _ ile: F) {
        func widac(_ r: CGRect) -> F { 1 - ile * gladko((r.applying(m).midY - od) / (do_ - od)) }
        napisy = napisy.map { var q = $0; q.a *= widac($0.pole); return q }
        znaki = znaki.map { Znak(t: $0.t, pole: $0.pole, a: $0.a * widac($0.pole)) }
    }
    // Napis przycięty przez swoje okienko, tak jak zdanie w stopce, którego początek ucieka pod światło: liczy się tylko to, co z niego widać.
    func przytnij(_ r: CGRect, od ktory: Int, mgla: F = 0, _ zPrawej: F = 0) {
        guard napisy.count > ktory else { return } // ledwo widocznego w ogóle nie zapisano
        var o = napisy.removeLast(); let q = o.pole.intersection(r)
        if !q.isNull, q.width > 1 { o.ucieta = q.width < o.pole.width - 0.5 || q.minX < r.minX + mgla || q.maxX > r.maxX - zPrawej; o.pole = q; napisy.append(o) }
    }
    fileprivate func dopisz(_ z: Zlozony, _ m: CGAffineTransform, _ r: CGRect, _ a: F) { if a > 0.02 { napisy.append(Napis(t: z.tekst, pole: r.applying(m), a: a)) } }
}

final class Pedzel {
    static var zapis: Zapis?
    let c: CGContext
    private var al: F = 1
    init(_ c: CGContext) { self.c = c }

    var a: F { get { al } set { al = newValue; c.setAlpha(ogr(newValue)) } }

    func z(_ rysuj: () -> Void) {
        let bylo = al
        c.saveGState(); rysuj(); c.restoreGState()
        al = bylo
    }
    func przesun(_ x: F, _ y: F) { c.translateBy(x: x, y: y) }
    func skaluj(_ s: F) { c.scaleBy(x: s, y: s) }
    func farba(_ b: Barwa) { c.setFillColor(red: b.r, green: b.g, blue: b.b, alpha: b.a) }
    func kreska(_ b: Barwa, _ szer: F) { c.setStrokeColor(red: b.r, green: b.g, blue: b.b, alpha: b.a); c.setLineWidth(szer); c.setLineCap(.round); c.setLineJoin(.round) }
    func wypelnij(_ p: CGPath, _ b: Barwa) { farba(b); c.addPath(p); c.fillPath() }
    func kolo(_ x: F, _ y: F, _ r: F, _ b: Barwa) { guard r > 0 else { return }; farba(b); c.fillEllipse(in: CGRect(x: x - r, y: y - r, width: 2 * r, height: 2 * r)) }

    static func zaokr(_ x: F, _ y: F, _ w: F, _ h: F, _ r: F) -> CGPath {
        let q = max(0, min(r, w / 2, h / 2))
        return CGPath(roundedRect: CGRect(x: x, y: y, width: max(0, w), height: max(0, h)), cornerWidth: q, cornerHeight: q, transform: nil)
    }
    func plyta(_ x: F, _ y: F, _ w: F, _ h: F, _ r: F, _ b: Barwa) { guard w > 0, h > 0 else { return }; wypelnij(Self.zaokr(x, y, w, h, r), b) }

    // y to środek małych liter, nie linia pisma: tak łatwiej stawia się napis obok światła i przycisku.
    func napis(_ t: String, _ x: F, _ y: F, st: F = 15, waga: NSFont.Weight = .medium, _ b: Barwa = .biel(1), _ rown: Rownanie = .lewo, cyfry: Bool = false) {
        guard !t.isEmpty else { return }
        let z = Zlozony.z(t, st, waga, cyfry: cyfry)
        znaki(z, rown == .lewo ? x : rown == .srodek ? x - z.szer / 2 : x - z.szer, y, st) { _ in b }
    }
    // Każdy znak we własnym kolorze: słowa jaśnieją pod światłem, a te na żywo odsłaniają się od lewej.
    func znak(_ t: String, _ x: F, _ y: F, _ w: F, _ h: F, _ a: F = 1) { if let q = Self.zapis, al * a > 0.02 { q.znaki.append(Zapis.Znak(t: t, pole: CGRect(x: x, y: y, width: w, height: h).applying(c.ctm), a: al * a)) } }
    func odnotuj(_ z: Zlozony, _ x: F, _ y: F, _ st: F, _ a: F) { if let q = Self.zapis, z.szer > 1 { q.dopisz(z, c.ctm, CGRect(x: x, y: y - st * 0.36, width: z.szer, height: st * 0.72), al * a) } }
    func znaki(_ z: Zlozony, _ x: F, _ y: F, _ st: F, _ kolor: (F) -> Barwa) {
        if Self.zapis != nil { odnotuj(z, x, y, st, kolor(x + z.szer / 2).a) }
        c.textMatrix = CGAffineTransform(scaleX: 1, y: -1)
        let dol = -(y + st * 0.355), bylo = al
        for q in z.znaki {
            let b = kolor(x + q.x + q.szer / 2)
            if b.a * bylo < 0.004 { continue }
            var g = q.g, p = CGPoint(x: x + q.x, y: dol)
            if q.kolorowy { c.setAlpha(ogr(bylo * b.a)) } else { farba(b) }
            CTFontDrawGlyphs(q.f, &g, &p, 1, c)
            if q.kolorowy { c.setAlpha(ogr(bylo)) }
        }
    }
    // Gotowy obraz kładzie się co do punktu ekranu: jest ostry, a system go kopiuje, zamiast liczyć każdy punkt od nowa. Powiększany w ruchu liczy się jak dawniej.
    func obraz(_ o: CGImage, _ r: CGRect, _ jakosc: CGInterpolationQuality = .high) {
        let m = c.userSpaceToDeviceSpaceTransform, d = r.applying(m)
        let wprost = abs(d.width - CGFloat(o.width)) < 1.5 && abs(d.height - CGFloat(o.height)) < 1.5 && m.b == 0 && m.c == 0 && m.a != 0 && m.d != 0
        let q = wprost ? CGRect(x: d.minX.rounded(), y: d.minY.rounded(), width: CGFloat(o.width), height: CGFloat(o.height)).applying(m.inverted()) : r
        z { c.interpolationQuality = wprost ? .none : jakosc; c.translateBy(x: q.minX, y: q.maxY); c.scaleBy(x: 1, y: -1); c.draw(o, in: CGRect(origin: .zero, size: q.size)) }
    }

    // Napis wychodzi spod jasnej krawędzi: u od 0 do 1.
    func odslon(_ t: String, _ x: F, _ y: F, st: F, waga: NSFont.Weight = .medium, _ u: F, _ b: Barwa) {
        let z = Zlozony.z(t, st, waga), e = miedzy(-34, z.szer + 4, ogr(u))
        if u >= 1 { znaki(z, x, y, st) { _ in b }; return }
        znaki(z, x, y, st) { X in var k = b; k.a *= 1 - ogr((X - x - e) / 34); return k }
    }
}

func szer(_ t: String, _ st: F, _ waga: NSFont.Weight = .medium) -> F { Zlozony.z(t, st, waga).szer }

// ---------- co schodzi, a co wchodzi ----------

// To, co schodzi z wyspy, jest już tylko obrazkiem: gaśnie, unosząc się o parę punktów. Nowa treść wchodzi, gdy stara prawie zgasła,
// więc dwa teksty nigdy nie leżą na sobie, a stan pod spodem może się od razu zmienić.
struct Zejscie {
    let kawalki: [(obraz: CGImage, pole: CGRect)], pole: CGRect, napisy: [Zapis.Napis]
    var od: F = 0
    var a: F { let u = ogr(1 - od / Tempo.zejscie); return u * u.squareRoot() }
    var koniec: Bool { od >= Tempo.zejscie }

    // Obraz jest w większości pusty. Kładą się tylko pasy, w których coś jest, więc gaśnięcie kosztuje tyle, ile było treści, a nie tyle, ile ma wyspa.
    static func pasy(_ c: CGContext) -> [CGRect] {
        guard let dane = c.data else { return [] }
        let slow = c.width / 2, krok = c.bytesPerRow, przerwa = 10
        var pasy: [(y0: Int, y1: Int, x0: Int, x1: Int)] = []
        for y in 0..<c.height {
            let w = dane.advanced(by: y * krok).assumingMemoryBound(to: UInt64.self)
            var l = 0; while l < slow, w[l] == 0 { l += 1 }
            guard l < slow else { continue }
            var r = slow - 1; while w[r] == 0 { r -= 1 }
            if let o = pasy.last, y - o.y1 <= przerwa { pasy[pasy.count - 1] = (o.y0, y + 1, min(o.x0, l), max(o.x1, r + 1)) } else { pasy.append((y, y + 1, l, r + 1)) }
        }
        return pasy.map { CGRect(x: 2 * $0.x0, y: $0.y0, width: 2 * ($0.x1 - $0.x0), height: $0.y1 - $0.y0) }
    }

    // Pod spodem jest sama czerń, więc przezroczysty obraz to to samo co cały obraz przykryty czernią. Tyle że ten drugi system liczy dwa razy szybciej.
    // Tak gaśnie każdy pas, który w całości leży w wyspie. Tam, gdzie właśnie przejeżdża krawędź, czerń pogrubiłaby jej wygładzony brzeg.
    func rysuj(_ p: Pedzel, wSrodku: (CGRect) -> Bool) {
        guard a > 0.01 else { return }
        let dy = -5 * (1 - a)
        for k in kawalki {
            let r = k.pole.offsetBy(dx: 0, dy: dy), q = r.insetBy(dx: -1, dy: -1), naCzerni = p.a > 0.999 && wSrodku(q)
            p.z {
                if !naCzerni { p.a *= a }
                p.obraz(k.obraz, r, .low)
                if naCzerni { p.farba(.czern(1 - a)); p.c.fill(q) }
            }
        }
        if let z = Pedzel.zapis { z.napisy += napisy.map { Zapis.Napis(t: $0.t, pole: $0.pole.offsetBy(dx: pole.minX, dy: pole.minY + dy).applying(p.c.ctm), a: $0.a * a, zmienna: $0.zmienna, ruchoma: $0.ruchoma) } }
    }
}

// Jeden napis, który się zmienia: stary odchodzi w górę, a nowy wchodzi od dołu, gdy tamtego prawie nie widać.
struct Podmiana: Equatable {
    private(set) var t: String, dawny = "", od: F = 9
    init(_ t: String) { self.t = t }
    mutating func na(_ nowy: String) {
        guard nowy != t else { return }
        if Spr.spokojnie { dawny = ""; t = nowy; od = 9; return }
        if od > 0.08 { dawny = t }
        t = nowy; od = 0
    }
    mutating func krok(_ d: F) { if od < 9 { od = Spr.spokojnie ? 9 : od + d } }
    var stoi: Bool { od > 0.36 }
    var stary: F { dawny.isEmpty ? 0 : ogr(1 - od / 0.10) } // nigdy nie widać dwóch napisów w jednym miejscu
    var nowy: F { wejscie(od - (dawny.isEmpty ? 0 : 0.10), 0.22) }
}

extension Pedzel {
    func podmiana(_ q: Podmiana, _ x: F, _ y: F, st: F, waga: NSFont.Weight = .medium, do ile: F = 9999, _ b: Barwa = .biel(1), _ rown: Rownanie = .lewo, cyfry: Bool = false) {
        func skr(_ t: String) -> String { ile > 9000 ? t : Napisy.skroc(t, do: ile, Zlozony.pismo(st, waga)) }
        if q.stary > 0.01 { z { a *= q.stary; napis(skr(q.dawny), x, y - 5 * (1 - q.stary), st: st, waga: waga, b, rown, cyfry: cyfry) } }
        if q.nowy > 0.01 { z { a *= q.nowy; napis(skr(q.t), x, y + 5 * (1 - q.nowy), st: st, waga: waga, b, rown, cyfry: cyfry) } }
    }

    // Brzeg, który jeszcze jedzie, nie tnie liter: treść wychodzi spod niego jak z mgły. Tło jest czarne, więc wystarczy położyć czerń.
    static let mgla = CGGradient(colorSpace: CGColorSpaceCreateDeviceRGB(), colorComponents: [0, 0, 0, 0, 0, 0, 0, 0.55, 0, 0, 0, 1], locations: [0, 0.5, 1], count: 3)!
    // System liczy przejście w każdym punkcie, w którym wolno mu malować, także tam, gdzie nic nie widać. Dlatego najpierw zostaje sam pas przy brzegu.
    func mgla(_ od: CGPoint, _ do_: CGPoint) {
        let daleko: F = 4000, x = (od.x * 2).rounded(do_.x < od.x ? .up : .down) / 2, y = (od.y * 2).rounded(do_.y < od.y ? .up : .down) / 2
        z {
            c.clip(to: od.x == do_.x ? CGRect(x: -daleko, y: do_.y > od.y ? y : y - daleko, width: 2 * daleko, height: daleko) : CGRect(x: do_.x > od.x ? x : x - daleko, y: -daleko, width: daleko, height: 2 * daleko))
            c.drawLinearGradient(Self.mgla, start: od, end: do_, options: [.drawsAfterEndLocation])
        }
    }
    // Czerń od tej wysokości w dół, z miękkim brzegiem. Sprawdzian też ma wiedzieć, że tego, co pod nią, nie widać.
    func zaslon(od: F, do_: F, _ ile: F) {
        z { a *= ile; mgla(CGPoint(x: 0, y: od), CGPoint(x: 0, y: do_)) }
        Self.zapis?.zaslon(c.ctm.inverted(), od, do_, ogr(ile * al))
    }
}

// ---------- światło ----------

// Poświata gaśnie jak dzwon, więc na czerni nie widać jej brzegu.
enum Poswiata {
    static func gradient(_ r: F, _ g: F, _ b: F) -> CGGradient {
        let t: [F] = [0, 0.12, 0.25, 0.4, 0.55, 0.7, 0.85, 1]
        let k: [F] = t.flatMap { (q: F) -> [F] in [r, g, b, (exp(-4.6 * q * q) - exp(-4.6)) / (1 - exp(-4.6))] }
        return CGGradient(colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!, colorComponents: k, locations: t, count: t.count)!
    }
    static let bursztyn = gradient(1, 178 / 255, 82 / 255), jasna = gradient(1, 214 / 255, 138 / 255), cieplo = gradient(1, 0.80, 0.48)
}

extension Pedzel {
    func poswiata(_ x: F, _ y: F, _ R: F, _ g: CGGradient, _ sila: F) {
        guard sila > 0.004, R > 0 else { return }
        z {
            a *= sila
            c.drawRadialGradient(g, startCenter: CGPoint(x: x, y: y), startRadius: 0, endCenter: CGPoint(x: x, y: y), endRadius: R, options: [])
        }
    }

    // Świetlik: przygasły żarzy się jak węgielek, jasny ma prawie biały środek. W locie światło lekko się wydłuża.
    func swiatlo(_ x: F, _ y: F, _ j: F, _ r: F = 1, kat: F = 0, ped: F = 0) {
        guard j > 0.01 else { return }
        let jj = min(1.35, j), k = r.squareRoot(), q = ogr(jj)
        poswiata(x, y, (11 + 11 * q) * r, Poswiata.bursztyn, 0.40 * pow(jj, 1.35))
        poswiata(x, y, (3.6 + 3.4 * q) * k, Poswiata.jasna, 0.92 * pow(q, 0.9))
        z {
            przesun(x, y); c.rotate(by: kat)
            let d = (0.95 + 0.75 * q) * k, dl = d * (1 + 0.55 * ped), sz = d * (1 - 0.16 * ped)
            farba(Barwa(r: miedzy(226, 255, q) / 255, g: miedzy(150, 250, pow(q, 0.8)) / 255, b: miedzy(66, 232, q) / 255, a: min(1, 0.42 + 0.75 * jj)))
            c.fillEllipse(in: CGRect(x: -0.25 * dl * ped - dl, y: -sz, width: 2 * dl, height: 2 * sz))
        }
    }

    // Ten sam znak na zrobiony krok, zaznaczoną rzecz i pracę agenta. u: ile już narysował świetlik.
    static let ptak: [CGPoint] = [CGPoint(x: -4.4, y: 0.2), CGPoint(x: -1.4, y: 3.3), CGPoint(x: 4.8, y: -4)]
    static func czubek(_ u: F) -> CGPoint {
        let l: F = 0.32, a = ptak[0], b = ptak[1], d = ptak[2]
        if u < l { let q = ogr(u / l); return CGPoint(x: miedzy(a.x, b.x, q), y: miedzy(a.y, b.y, q)) }
        let q = ogr((u - l) / (1 - l)); return CGPoint(x: miedzy(b.x, d.x, q), y: miedzy(b.y, d.y, q))
    }
    func ptaszek(_ x: F, _ y: F, _ u: F) {
        guard u > 0.02 else { return }
        z {
            przesun(x, y); kreska(.krem, 2)
            c.move(to: Self.ptak[0])
            if u > 0.32 { c.addLine(to: Self.ptak[1]) }
            c.addLine(to: Self.czubek(ogr(u))); c.strokePath()
        }
    }
    func iks(_ x: F, _ y: F, _ r: F, ramie: F, _ szer: F) {
        kreska(.krem, szer)
        c.move(to: CGPoint(x: x - ramie, y: y - ramie)); c.addLine(to: CGPoint(x: x + ramie, y: y + ramie))
        c.move(to: CGPoint(x: x + ramie, y: y - ramie)); c.addLine(to: CGPoint(x: x - ramie, y: y + ramie)); c.strokePath()
    }
    // Mały iks przy wierszu wychodzi dopiero pod kursorem.
    func iksik(_ x: F, _ y: F, _ n: F, _ wc: F) {
        let n = ogr(n)
        guard n > 0.02 else { return }
        z { a *= n; przesun(x, y); skaluj(miedzy(0.7, 1, n) * (1 - 0.1 * wc)); kolo(0, 0, 10.5, .biel(0.18 + 0.10 * wc)); iks(0, 0, 10.5, ramie: 3.2, 1.7) }
    }
    // jasna: od 0 do 1, bo wybrany przycisk się rozjaśnia, a nie przeskakuje. Napis ciemnieje dopiero wtedy, gdy ma pod sobą jasne tło.
    func pigulka(_ x: F, _ y: F, _ w: F, _ h: F, _ t: String, _ n: F, _ wc: F, jasna: F = 0, zmiana: Podmiana? = nil) {
        z {
            let j = ogr(jasna), k = Barwa.krem, u = gladko((j - 0.42) / 0.16)
            przesun(x + w / 2, y + h / 2); skaluj(1 - 0.045 * wc)
            a *= miedzy(1, miedzy(0.90, 1, ogr(n)), j)
            plyta(-w / 2, -h / 2, w, h, h / 2, Barwa(r: 1, g: miedzy(1, k.g, j), b: miedzy(1, k.b, j), a: miedzy(0.14 + 0.09 * n + 0.05 * wc, 1, j)))
            let b = Barwa(r: miedzy(1, 0.106, u), g: miedzy(1, 0.082, u), b: miedzy(1, 0.035, u))
            if let zmiana { podmiana(zmiana, 0, 0, st: 14, do: w - 14, b, .srodek) } else { napis(szer(t, 14) > w - 14 ? Napisy.skroc(t, do: w - 14, Zlozony.pismo(14, .medium)) : t, 0, 0, st: 14, b, .srodek) }
        }
    }
    static let profil: [F] = [5, 11, 16, 9, 4]
    // Pięć słupków głosu. Słuchająca Sowa ma je zawsze w tym samym miejscu.
    // zbior: ile już zebrały się w punkcie `w`. Głos nie znika pod światłem myśli, tylko się w nie zamienia.
    func paski(_ x: F, _ y: F, _ m: F, k: F = 1, jasnosc: F = 0.96, zbior: F = 0, w: CGPoint = .zero) {
        for (i, h) in Self.profil.enumerated() {
            let sz = 2.5 * k, hh = miedzy((3 + h * ogr(m)) * k, sz, zbior)
            plyta(miedzy(x + 5 * k * F(i), w.x - sz / 2, zbior), miedzy(y, w.y, zbior) - hh / 2, sz, hh, sz / 2, .biel(jasnosc))
        }
    }
    // Minutnik to księżyc: im mniej czasu, tym mniej go widać.
    func ksiezyc(_ x: F, _ y: F, _ r: F, _ f: F) {
        z {
            przesun(x, y); kolo(0, 0, r, .biel(0.085))
            guard f > 0.004 else { return }
            poswiata(0, 0, r * 1.7, Poswiata.cieplo, 0.30 * f)
            let e = 2 * f - 1, p = CGMutablePath(), b = max(0.01, abs(e) * r)
            for i in 0...40 { let q = -F.pi / 2 - F(i) / 40 * .pi, v = CGPoint(x: r * cos(q), y: r * sin(q)); if i == 0 { p.move(to: v) } else { p.addLine(to: v) } }
            for i in 0...40 { let q = F.pi / 2 - F(i) / 40 * .pi; p.addLine(to: CGPoint(x: (e > 0 ? 1 : -1) * b * cos(q), y: r * sin(q))) }
            p.closeSubpath(); wypelnij(p, .krem)
            c.addPath(p); c.clip()
            for (a, b, q) in [(-0.34, -0.30, 0.24), (-0.52, 0.26, 0.15), (0.10, 0.34, 0.30), (0.36, -0.24, 0.17), (-0.08, -0.62, 0.10)] as [(F, F, F)] {
                kolo(a * r, b * r, q * r, Barwa(r: 0.77, g: 0.69, b: 0.53, a: 0.22))
            }
        }
    }
}

// Jeden błysk: wzbija się w mig, gaśnie powoli.
func blysk(_ t: F) -> F { t < 0 ? 0 : t < 0.09 ? gladko(t / 0.09) : exp(-(t - 0.09) / 0.30) }
// Kilka fal naraz: lot, który nigdy się nie powtarza, ale też nigdy nie skacze.
func szmer(_ t: F, _ f: F) -> F { 0.52 * sin(t * 0.9 + f * 2.1) + 0.31 * sin(t * 1.63 + f * 4.7) + 0.17 * sin(t * 2.71 + f * 7.9) }

struct Swietlik {
    var x: Spr, y: Spr, j = Spr(0, 0.4, 1)
    var f: F                    // własny rytm
    var z: F                    // jak blisko nas leci: bliższy jest większy i jaśniejszy
    var b: F = 9                // ile czasu od błysku
    var w: F = 1                // w którą stronę się podrywa
    var lata = true, start = false, osiadl = false, pisze = false // pisze: stoi na końcu tego, co Sowa właśnie pisze
    var naZiemi = Spr(1, 0.30, 0.9) // 1 leci, 0 siedzi
    var kat: F = -1, ped: F = 0
    var slad: [(x: F, y: F, m: F, t: F)] = []
    private var probka: F = 0

    static let sladS: F = 0.36, sladDl: F = 34 // ślad jest krótki: długi wyglądał jak kreska lasera przez całą wyspę

    init(_ x: F, _ y: F, _ f: F) { self.x = Spr(x, 0.62, 0.80); self.y = Spr(y, 0.62, 0.80); self.f = f; z = 0.82 + 0.30 * abs(sin(f * 3.1)) }

    mutating func krok(_ d: F, _ T: F) {
        x.krok(d); y.krok(d); j.krok(d); naZiemi.krok(d)
        let v = hypot(x.v, y.v)
        ped = miedzy(ped, ogr(v / 170), ogr(d * 14))
        if v > 9 { let k = atan2(y.v, x.v) - kat; kat += atan2(sin(k), cos(k)) * ogr(d * 11) }
        probka += d
        if probka > 1 / 90 {
            probka = 0
            if v > 2 || !slad.isEmpty { slad.append((x.x, y.x, ogr(j.x) * ogr(v / 26), T)) }
            while let s = slad.first, T - s.t > Self.sladS { slad.removeFirst() }
            if v < 2, slad.allSatisfy({ $0.m < 0.05 }) { slad.removeAll(keepingCapacity: true) }
        }
    }
    var stoi: Bool { x.stoi && y.stoi && j.stoi && naZiemi.stoi && slad.isEmpty }

    // Ślad jak na zdjęciu z długim czasem, ale krótki: cztery coraz krótsze pociągnięcia na sobie, jaśniej i grubiej przy głowie.
    func smuga(_ p: Pedzel) {
        guard slad.count > 2 else { return }
        var ps = [CGPoint(x: x.x, y: y.x)], dl: F = 0, moc: F = 0
        for s in slad.reversed() {
            let o = ps[ps.count - 1], q = CGPoint(x: s.x, y: s.y), k = hypot(q.x - o.x, q.y - o.y)
            if k < 0.4 { continue }
            if dl + k > Self.sladDl { let u = (Self.sladDl - dl) / k; ps.append(CGPoint(x: miedzy(o.x, q.x, u), y: miedzy(o.y, q.y, u))); dl = Self.sladDl; break }
            ps.append(q); dl += k; moc = max(moc, s.m)
        }
        moc *= ogr(naZiemi.x) // siedzące światło, które jedzie razem z wierszem, nie ciągnie za sobą kreski
        guard ps.count > 2, moc > 0.02, dl > 3 else { return }
        p.z {
            p.c.setLineCap(.round); p.c.setLineJoin(.round)
            for k in 0..<4 {
                let ile = max(2, Int((F(ps.count) * (1 - F(k) * 0.24)).rounded()))
                p.c.move(to: ps[0])
                for m in 1..<(ile - 1) { p.c.addQuadCurve(to: CGPoint(x: (ps[m].x + ps[m + 1].x) / 2, y: (ps[m].y + ps[m + 1].y) / 2), control: ps[m]) }
                p.c.addLine(to: ps[ile - 1])
                p.c.setStrokeColor(red: 1, green: miedzy(170, 220, F(k) / 3) / 255, blue: miedzy(74, 150, F(k) / 3) / 255, alpha: 0.12 * moc * ogr(j.x * 1.4))
                p.c.setLineWidth((0.8 + 0.5 * F(k)) * z); p.c.strokePath()
            }
        }
    }
    func rysuj(_ p: Pedzel, _ gdzie: CGPoint? = nil, mnoz: F = 1) {
        let l = ogr(naZiemi.x)
        let X = gdzie?.x ?? x.x, Y = gdzie?.y ?? y.x
        p.swiatlo(X, Y, j.x * mnoz, miedzy(0.86, z, l), kat: kat, ped: ped * l); p.znak("światło", X - 2, Y - 2, 4, 4, j.x * mnoz)
    }
}

// Oko agenta liczy ruch od chwili, a nie krokami: wartość w drodze do celu. Nowy cel przejmuje ją tam, gdzie właśnie jest,
// więc dwa szybkie kroki jeden po drugim nie szarpią.
struct Przejscie: Equatable {
    private(set) var od: CGFloat
    private(set) var cel: CGFloat
    private var start = -Double.infinity
    var okres = 0.42
    var tlumienie = 0.86

    init(_ wartosc: CGFloat, okres: Double = 0.42, tlumienie: Double = 0.86) {
        od = wartosc; cel = wartosc
        self.okres = okres; self.tlumienie = tlumienie
    }

    func wartosc(_ teraz: Double, spokojnie: Bool = false) -> CGFloat {
        let t = teraz - start
        guard !spokojnie, t < okres * 4 else { return cel }
        guard t > 0 else { return od }
        let w = 2 * .pi / okres, wd = w * (1 - tlumienie * tlumienie).squareRoot()
        let reszta = exp(-tlumienie * w * t) * (cos(wd * t) + tlumienie * w / wd * sin(wd * t))
        return cel - (cel - od) * CGFloat(reszta)
    }

    // Nowe tempo dopiero po odczytaniu położenia: inaczej to, co jest w drodze, przeskoczyłoby w inne miejsce.
    mutating func idz(do nowy: CGFloat, _ teraz: Double, po opoznienie: Double = 0, okres nowyOkres: Double? = nil) {
        guard nowy != cel else { return }
        od = wartosc(teraz); cel = nowy; start = teraz + opoznienie
        okres = nowyOkres ?? okres
    }
}
