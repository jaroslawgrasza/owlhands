// Myśl, która okazała się rzeczą do pokazania: światło siada w jednym miejscu i rozwija się w widget. Sowa składa go sama z tych samych
// klocków co reszta notcha: światło jest punktem na wykresie, ptaszek zrobioną rzeczą, księżyc czasem, a zdjęcie otwiera się jak oko.

import AppKit

class Widget {
    let nr: Int
    var W: F { Dziupla.pracaW }
    var H: F { 70 }
    var L: F { -W / 2 + 22 }
    var R: F { W / 2 - 22 }
    var wzrok = CGPoint.zero, obrot: F = 0, dziob: F = 0
    var zywy: Bool { false }
    var pisze: CGPoint? { nil }                  // Sowa jeszcze dopisuje: tu siedzi światło, które prowadzi następny wiersz
    var widacDo: F { 0 }                         // dokąd w tej chwili sięga to, co już napisane
    var slucha: Bool { false }                   // czeka, aż coś powiesz
    var opis: String { "" }                      // dla czytnika ekranu
    var guziki: [(nr: Int, napis: String, pole: CGRect)] { [] }
    var naj: [Spr] = [], wc: [Spr] = []
    init(_ nr: Int) { self.nr = nr }
    func trafia(_ x: F, _ y: F) -> Int? { guziki.first { $0.pole.insetBy(dx: -2, dy: -2).contains(CGPoint(x: x, y: y)) }?.nr }
    var samSieChowa: Bool { false }
    func klik(_ i: Int, _ d: Dziupla) {}
    func nacisk(_ i: Int, _ x: F, _ y: F, _ s: Dziupla) {}  // przeciąganie: suwak i płótno mini aplikacji
    func ciag(_ i: Int, _ x: F, _ y: F, _ s: Dziupla) {}
    func pusc(_ i: Int, _ s: Dziupla) {}
    func tik(_ d: F, _ od: F, _ s: Dziupla) {}
    func przedRuchem(_ s: Dziupla) {}            // raz na klatkę, zanim wyspa policzy swój rozmiar: tu zmienia się układ
    func klatka(_ s: Dziupla) {}                 // raz na klatkę, po ruchu
    func schowany(_ s: Dziupla) {}
    func rysuj(_ p: Pedzel, _ s: Dziupla) {}

    final func tikGuzikow(_ d: F, _ s: Dziupla) {
        let ile = (guziki.map(\.nr).max() ?? -1) + 1
        while naj.count < ile { naj.append(Spr(0, 0.2, 1)); wc.append(Spr(0, 0.2, 0.62)) }
        let k = s.jest ? s.co(s.mysz.x, s.mysz.y) : nil
        for i in naj.indices {
            naj[i].cel = k == .widget(i) ? 1 : 0; wc[i].cel = s.wcis && s.trzymana == .widget(i) ? 1 : 0
            naj[i].krok(d); wc[i].krok(d)
        }
    }
}

// Widget, który po schowaniu żyje dalej: ma swój znak w uchu notcha i wiersz pod skrzydłami.
class ZywyWidget: Widget {
    private(set) var ux = Spr(0, Tempo.ruch), uy = Spr(16, Tempo.ruch), uj = Spr(0, 0.16, 1), un = Spr(0, Tempo.palec), wy = Spr(0, Tempo.ruch)
    private(set) var naLiscie = false            // jego znak świeci teraz w wierszu, a nie w uchu
    var klucz: String { "\(nr)" }
    var zyje: Bool { true }
    var odlozony = false // zamknięty iksem, ale jeszcze żyje
    var szerUcha: F { 18 }
    var wiersz: (glowne: String, obok: String) { ("", "") }
    var rusza: Bool { !ux.stoi || !uy.stoi || !uj.stoi || !un.stoi || !wy.stoi }
    func rysujUcho(_ p: Pedzel, wRzedzie: Bool) {}
    func uplynelo(_ ile: F, _ s: Dziupla) {}
    func pobudka(_ widac: Bool) -> F? { nil }    // za ile sekund zegar ma się obudzić
    func zamknij(_ s: Dziupla) {}
    func gasnij(_ d: F) { uj.cel = 0; uj.krok(d) }
    // Znak gaśnie w uchu i zapala się w swoim wierszu: nie leci w poprzek wyspy, przez oczy i przyciski.
    func wRzedzie(_ d: F, wiersz: F, ucho: CGPoint, lista: Bool, rusza: Bool, widac: Bool, naj: Bool) {
        if lista, rusza, wy.x != 0 { wy.cel = wiersz } else { wy.skok(wiersz) }
        if naLiscie != lista, uj.x < 0.04 { naLiscie = lista; ux.skok(lista ? -236 : ucho.x); uy.skok(lista ? wiersz + 8 : ucho.y) }
        if ux.x == 0, uj.x == 0 { ux.skok(ucho.x); uy.skok(ucho.y) }
        ux.cel = naLiscie ? -236 : ucho.x; if naLiscie { uy.skok(wy.x + 8) } else { uy.cel = ucho.y }
        uj.cel = widac && naLiscie == lista ? 1 : 0; un.cel = naj ? 1 : 0
        ux.krok(d); uy.krok(d); uj.krok(d); un.krok(d); wy.krok(d)
    }
}

func zrobWidget(_ w: [String: Any], _ s: Dziupla) -> Widget? {
    let nr = w["nr"] as? Int ?? 0, tytul = sierotki(w["tytul"] as? String ?? "")
    switch w["rodzaj"] as? String {
    case "minutnik": return Minutnik(nr, tytul, F(w["sekundy"] as? Double ?? 60), gotowe: sierotki(w["gotowe"] as? String ?? ""))
    case "tablica", "lista", "wykres", "karta": let t = Tablica(w, s); return t.pusta && !t.pisany ? nil : t
    case "zdjecia":
        let z = (w["zdjecia"] as? [[String: Any]] ?? []).prefix(12).compactMap { q in (q["plik"] as? String).flatMap { Zdjecie($0, sierotki(q["opis"] as? String ?? "")) } }
        return z.isEmpty ? nil : Zdjecia(nr, z)
    case "plik": return KartaPliku(nr, w["sciezka"] as? String ?? "", tytul, w["czynnosci"] as? [String] ?? [])
    default: return nil
    }
}

// Minutnik to księżyc: im mniej czasu, tym mniej go widać. W nowiu Sowa się odzywa. Po chwili schodzi do ucha notcha i tam ubywa.
final class Minutnik: ZywyWidget {
    let tytul: String, napisGotowe: String
    private(set) var zostalo: F, cale: F, gotowy = false
    private var r = Spr(0, 0.42, 0.72), f = Spr(1, 0.5, 1), czasW: F = 0, kon: F = 0, cyfry = Cyfry(), dolozone = false
    override var klucz: String { "minutnik\(nr)" }
    override var zyje: Bool { !gotowy }
    override var samSieChowa: Bool { !gotowy }
    override var wiersz: (glowne: String, obok: String) { (czas, tytul) }
    override func rysujUcho(_ p: Pedzel, wRzedzie: Bool) { p.ksiezyc(ux.x, uy.x, wRzedzie ? 8.5 : 6.5, faza) }
    override func pobudka(_ widac: Bool) -> F? { gotowy ? nil : widac ? 0.2 : min(5, max(0.05, zostalo + 0.01)) }
    override var H: F { 158 }
    override var zywy: Bool { true }
    override var opis: String { gotowy ? napisGotowe : tr("{tytul}, zostało {czas}", ["tytul": tytul, "czas": czas]) }
    var czas: String {
        let t = Int(ceil(zostalo - 0.001)), g = t / 3600
        return g > 0 ? String(format: "%d:%02d:%02d", g, t / 60 % 60, t % 60) : String(format: "%d:%02d", t / 60, t % 60)
    }
    override var guziki: [(nr: Int, napis: String, pole: CGRect)] {
        gotowy ? [] : [(0, "+1 min", CGRect(x: R - 88, y: 60, width: 88, height: 34)), (1, "Stop", CGRect(x: R - 88, y: 98, width: 88, height: 34))]
    }
    override var rusza: Bool { super.rusza || !f.stoi }

    init(_ nr: Int, _ tytul: String, _ sekundy: F, gotowe: String) {
        self.tytul = tytul; zostalo = max(1, sekundy); cale = max(1, sekundy)
        napisGotowe = gotowe.isEmpty ? (tytul.isEmpty ? tr("Czas minął.") : tr("{tytul}: gotowe.", ["tytul": tytul])) : gotowe
        super.init(nr)
    }
    override func uplynelo(_ ile: F, _ s: Dziupla) {
        guard !gotowy else { return }
        zostalo = max(0, zostalo - ile)
        guard zostalo == 0 else { return }
        gotowy = true
        s.zywe.removeAll { $0 === self }
        var w: [String: Any] = ["t": "minutnik", "nr": nr, "tytul": tytul]
        if let nad = s.widget, nad !== self { w["pod"] = nad.nr; s.powiedzWStopce(napisGotowe) } else if s.widget !== self { s.zmien { s.pokazWidget(self) }; s.widgetOd = 1 }
        s.blask = 1; s.gra(.huhu, 0, 0); s.wyslij(w)
    }
    override func klik(_ i: Int, _ d: Dziupla) {
        if i == 0 { zostalo += 60; cale = max(cale, zostalo); dolozone = true; d.wyslij(["t": "minutnik_zostalo", "nr": nr, "sekundy": Double(zostalo.rounded())]); return }
        d.zywe.removeAll { $0 === self }; d.zmien { d.schowajWidget() }
        d.wyslij(["t": "schowaj", "co": "widget", "nr": nr]); d.wyslij(["t": "schowaj", "co": "minutnik", "nr": nr]) // zszedł z wierzchu i już nie odlicza: to dwie różne wiadomości, bo sam iks zostawia go w uchu
    }
    override func tik(_ d: F, _ od: F, _ s: Dziupla) {
        czasW = od; r.cel = od > 0 ? 42 : 0; r.krok(d); tikGuzikow(d, s)
        cyfry.na(czas, przewin: dolozone); cyfry.krok(d); dolozone = false
        f.cel = zostalo / cale; f.krok(d)
        if gotowy { kon += d; dziob = kon < 1.1 ? 0.9 * abs(sin(kon * 8.5)) : 0; wzrok = .zero } else { dziob = 0; wzrok = CGPoint(x: -0.6, y: 0.95) }
    }
    override func wRzedzie(_ d: F, wiersz: F, ucho: CGPoint, lista: Bool, rusza: Bool, widac: Bool, naj: Bool) {
        super.wRzedzie(d, wiersz: wiersz, ucho: ucho, lista: lista, rusza: rusza, widac: widac, naj: naj)
        f.cel = zostalo / cale; f.krok(d)
    }
    var faza: F { ogr(f.x) }
    override func rysuj(_ p: Pedzel, _ s: Dziupla) {
        let cx = L + 48, cy: F = 92
        func po(_ n: F, _ rys: () -> Void) { let u = wejscie(czasW - Tempo.rzad * n); if u > 0.01 { p.z { p.a *= u; p.przesun(0, Tempo.skok * (1 - u)); rys() } } }
        if r.x > 0.5 { p.ksiezyc(cx, cy, r.x, faza) }
        if gotowy { po(2) { p.napis(Napisy.skroc(napisGotowe, do: R - L - 116, Zlozony.pismo(20, .medium)), L + 116, cy, st: 20) }; return }
        po(2) { p.cyfry(cyfry, L + 116, tytul.isEmpty ? cy : 82, st: zostalo >= 3600 ? 36 : 44, waga: .light) }
        po(3) { p.napis(Napisy.skroc(tytul, do: R - L - 220, Zlozony.pismo(15, .medium)), L + 118, 117, st: 15, .biel(0.66)) }
        for (i, q) in guziki.enumerated() { po(3 + F(i)) { p.pigulka(q.pole.minX, q.pole.minY, q.pole.width, q.pole.height, q.napis, naj.indices.contains(i) ? naj[i].x : 0, wc.indices.contains(i) ? wc[i].x : 0) } }
    }
}

// Rozmiar zdjęcia znany jest od razu, a sam obraz dochodzi chwilę później z boku: duży plik nie zatrzymuje przez to ani jednej klatki.
// Składa się tam od razu w rozmiarze i barwach, w jakich leży na wyspie. Inaczej system przeliczałby go od nowa w każdej klatce ruchu.
final class Zdjecie {
    static var odRazu = false // film i próby nie czekają na drugi wątek
    static var barwy = CGColorSpaceCreateDeviceRGB() // okno wpisuje tu barwy swojego ekranu
    let rozmiar: CGSize, opis: String
    private(set) var obraz: CGImage?, gotowe = false
    private var pelne: CGImage?, cel = CGSize.zero
    init?(_ sciezka: String, _ opis: String) {
        let plik = URL(fileURLWithPath: (sciezka as NSString).expandingTildeInPath)
        guard let z = CGImageSourceCreateWithURL(plik as CFURL, nil), let o = CGImageSourceCopyPropertiesAtIndex(z, 0, nil) as? [CFString: Any],
              let w = o[kCGImagePropertyPixelWidth] as? CGFloat, let h = o[kCGImagePropertyPixelHeight] as? CGFloat, w > 0, h > 0 else { return nil }
        rozmiar = (o[kCGImagePropertyOrientation] as? Int ?? 1) > 4 ? CGSize(width: h, height: w) : CGSize(width: w, height: h); self.opis = opis
        func otworz() -> CGImage? {
            CGImageSourceCreateThumbnailAtIndex(z, 0, [kCGImageSourceCreateThumbnailFromImageAlways: true, kCGImageSourceCreateThumbnailWithTransform: true,
                                                       kCGImageSourceShouldCacheImmediately: true, kCGImageSourceThumbnailMaxPixelSize: 1100] as CFDictionary)
        }
        Self.zBoku(otworz) { [weak self] g in
            guard let self else { return }
            pelne = g
            if g == nil || cel == .zero { obraz = g; gotowe = true } else { zloz() }
        }
    }

    // Tyle miejsca zajmuje na wyspie całe zdjęcie. Zanim złoży się w nowym rozmiarze, leży to, co już jest.
    func naWyspie(_ r: CGSize) {
        guard abs(r.width - cel.width) > 0.6 || abs(r.height - cel.height) > 0.6 else { return }
        cel = r; zloz()
    }

    private func zloz() {
        guard let p = pelne else { return }
        let r = cel
        Self.zBoku({ Self.zloz(p, r) }) { [weak self] g in
            guard let self, cel == r else { return }
            obraz = g ?? p; gotowe = true
        }
    }

    static func zBoku(_ praca: @escaping () -> CGImage?, _ potem: @escaping (CGImage?) -> Void) {
        if odRazu { potem(praca()); return }
        DispatchQueue.global(qos: .userInitiated).async { let g = praca(); DispatchQueue.main.async { potem(g) } }
    }

    // Dwa punkty ekranu na punkt wyspy, w układzie bajtów okna: potem to już zwykłe kopiowanie.
    static func zloz(_ o: CGImage, _ r: CGSize) -> CGImage? {
        let pelny = [.none, .noneSkipFirst, .noneSkipLast].contains(o.alphaInfo), w = max(1, Int((r.width * 2).rounded())), h = max(1, Int((r.height * 2).rounded()))
        guard let c = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: barwy,
                                bitmapInfo: (pelny ? CGImageAlphaInfo.noneSkipFirst : .premultipliedFirst).rawValue | CGBitmapInfo.byteOrder32Little.rawValue) else { return nil }
        c.interpolationQuality = .high; c.draw(o, in: CGRect(x: 0, y: 0, width: w, height: h))
        return c.makeImage()
    }
}

// Zdjęcie otwiera się jak oko, a następne przychodzi mrugnięciem, razem z Sową. Wyspa dopasowuje się do kształtu zdjęcia.
final class Zdjecia: Widget {
    let zdjecia: [Zdjecie]
    private(set) var i = 0
    private var na: Int?, zmiana: F = 9, u = Spr(0, 0.62, 0.92), T: F = 0, otwarte = false
    private var podpis: Podmiana, przy = Spr(0, Tempo.ruch), brzeg = Spr(0, Tempo.ruch), dolP = Spr(0, Tempo.ruch) // światło wędruje do następnej kropki
    override var W: F { max(Dziupla.pracaW, pole.width + 44) } // wyspa ma kształt zdjęcia
    private var pole: CGSize { Self.miejsce(zdjecia[i].rozmiar) }
    private static func miejsce(_ o: CGSize) -> CGSize { // całe punkty: gotowe zdjęcie trafia w ekran co do punktu i jest ostre
        let prop = o.height / max(1, o.width), h = min(330, 482 * prop)
        return CGSize(width: (h / prop).rounded(), height: h.rounded())
    }
    private var maPodpis: Bool { zdjecia.count > 1 || !zdjecia[i].opis.isEmpty }
    override var H: F { 44 + pole.height + (maPodpis ? 46 : 22) }
    override var opis: String { zdjecia[i].opis.isEmpty ? tr("Zdjęcie {nr} z {ile}", ["nr": i + 1, "ile": zdjecia.count]) : zdjecia[i].opis }
    override var guziki: [(nr: Int, napis: String, pole: CGRect)] { zdjecia.count > 1 ? [(0, tr("Następne zdjęcie"), CGRect(x: -pole.width / 2, y: 44, width: pole.width, height: pole.height))] : [] }
    override var zywy: Bool { na != nil || !u.stoi || !zdjecia[i].gotowe || !podpis.stoi || !przy.stoi || !brzeg.stoi || !dolP.stoi }
    init(_ nr: Int, _ z: [Zdjecie]) { zdjecia = z; for q in z { q.naWyspie(Self.miejsce(q.rozmiar)) }; podpis = Podmiana(z[0].opis); super.init(nr); brzeg.skok(W / 2 - 22); dolP.skok(66 + pole.height) }
    override func klik(_ q: Int, _ d: Dziupla) { nastepne(d.mysz.x < -pole.width / 6 ? -1 : 1, d) }
    func nastepne(_ o: Int, _ d: Dziupla) {
        guard zdjecia.count > 1 else { return }
        na = ((na ?? i) + o + zdjecia.count) % zdjecia.count; zmiana = 0; d.mrug = 0
        podpis.na(zdjecia[na!].opis); przy.cel = F(na!)
    }
    override func tik(_ d: F, _ od: F, _ s: Dziupla) {
        zmiana += d; T += d
        // Oko otwiera się dopiero na gotowe zdjęcie: nigdy na puste miejsce.
        if let n = na { u.o = 0.20; u.t = 1; u.cel = 0; if zmiana > 0.17, zdjecia[n].gotowe { i = n; na = nil } }
        else if od > 0, zdjecia[i].gotowe { u.o = 0.46; u.t = 0.92; u.cel = 1 }
        u.krok(d); if u.x > 0.98 { otwarte = true }
        podpis.krok(d); przy.krok(d); brzeg.cel = W / 2 - 22; brzeg.krok(d); dolP.cel = 66 + pole.height; dolP.krok(d)
        wzrok = CGPoint(x: [0.6, -0.3, 0.35][i % 3], y: 0.95)
    }
    override func rysuj(_ p: Pedzel, _ s: Dziupla) {
        let q = ogr(u.x), w = pole.width, h = pole.height, y0: F = 44
        if q > 0.004 { p.z {
            // Powieki to superelipsa: zamknięta jest łukiem, otwarta prostokątem.
            let N = miedzy(1.5, 40, pow(q, 3.2)), a = w / 2 * miedzy(0.62, 1, gladko(q * 1.7)), b = h / 2 * q, oko = CGMutablePath()
            for k in 0...96 {
                let kat = F(k) / 96 * 2 * .pi, C = cos(kat), S = sin(kat)
                let v = CGPoint(x: a * (C < 0 ? -1 : 1) * pow(abs(C), 2 / N), y: y0 + h / 2 + b * (S < 0 ? -1 : 1) * pow(abs(S), 2 / N))
                if k == 0 { oko.move(to: v) } else { oko.addLine(to: v) }
            }
            oko.closeSubpath()
            p.c.addPath(Pedzel.zaokr(-w / 2, y0, w, h, 14)); p.c.clip(); p.c.addPath(oko); p.c.clip()
            let z = miedzy(1.14, 1, gladko(q)), cale = CGRect(x: -w / 2 * z, y: y0 + h / 2 - h / 2 * z, width: w * z, height: h * z)
            if let o = zdjecia[i].obraz { p.obraz(o, cale) }
            let cien = 0.5 * (1 - gladko(q * 1.3))
            if cien > 0.01 { p.farba(.czern(cien)); p.c.fill(cale) }
        } }
        guard maPodpis else { return }
        let ile = zdjecia.count, wjazd = otwarte ? 1 : gladko((q - 0.5) * 2), R = brzeg.x
        p.z { p.a *= wjazd; p.podmiana(podpis, -R, dolP.x, st: 14.5, do: 2 * R - (ile > 1 ? 16 * F(ile) + 14 : 0)) }
        guard ile > 1 else { return }
        for k in 0..<ile { p.swiatlo(R - 4 - 14 * F(ile - 1 - k), dolP.x, 0.22 * wjazd, 0.8) }
        p.swiatlo(R - 4 - 14 * (F(ile - 1) - przy.x), dolP.x, wjazd, 0.8)
    }
}

// Połknięty plik: ta sama ikona, tylko mała, i to, co da się z nią zrobić. Klik mówi to Sowie za Ciebie, ale można też po prostu powiedzieć.
final class KartaPliku: Widget {
    let nazwa: String, czynnosci: [String]
    private let ikona: Widok
    private var a = Spr(0, 0.36, 0.72), czasW: F = 0
    override var H: F { czynnosci.isEmpty ? 80 : 130 }
    override var opis: String { nazwa }
    override var guziki: [(nr: Int, napis: String, pole: CGRect)] {
        let n = F(czynnosci.count), sz = (R - L - 8 * (n - 1)) / max(1, n)
        return czynnosci.enumerated().map { ($0.offset, $0.element, CGRect(x: L + (sz + 8) * F($0.offset), y: 80, width: sz, height: 34)) }
    }
    override var zywy: Bool { czasW < 0.8 || !ikona.gotowe || !a.stoi || naj.contains { !$0.stoi } || wc.contains { !$0.stoi } }
    override var slucha: Bool { true } // można powiedzieć, co z nim zrobić
    init(_ nr: Int, _ sciezka: String, _ nazwa: String, _ czynnosci: [String]) {
        self.nazwa = nazwa; self.czynnosci = Array(czynnosci.prefix(3))
        ikona = Ikona.zBoku(sciezka)
        super.init(nr)
    }
    override func klik(_ i: Int, _ d: Dziupla) { d.wyslij(["t": "widget", "nr": nr, "i": i, "napis": czynnosci[i]]) }
    override func tik(_ d: F, _ od: F, _ s: Dziupla) {
        czasW = od; a.cel = od > 0 && ikona.gotowe ? 1 : 0; a.krok(d); tikGuzikow(d, s)
        obrot = od > 0.5 ? -0.20 : 0; wzrok = od < 0.8 ? CGPoint(x: -0.5, y: 0.9) : CGPoint(x: 0.2, y: 0.35)
    }
    override func rysuj(_ p: Pedzel, _ s: Dziupla) {
        let q = ogr(a.x, 0, 1.2), u = wejscie(czasW - Tempo.rzad)
        p.z { p.a *= u; p.napis(Napisy.skroc(nazwa, do: R - L - 34, Zlozony.pismo(16, .medium)), L + 32, 54 + Tempo.skok * (1 - u), st: 16) }
        p.z {
            p.a *= ogr(q); p.przesun(L + 11, 54); p.skaluj(q)
            if let o = ikona.obraz { p.obraz(o, CGRect(x: -12, y: -12, width: 24, height: 24)) }
        }
        for (i, b) in guziki.enumerated() {
            let u = wejscie(czasW - Tempo.rzad * F(2 + i))
            p.z { p.a *= u; p.pigulka(b.pole.minX, b.pole.minY + Tempo.skok * (1 - u), b.pole.width, 34, b.napis, naj.indices.contains(i) ? naj[i].x : 0, wc.indices.contains(i) ? wc[i].x : 0) }
        }
    }
}

// Ikona pliku kosztuje system tyle co cała klatka, więc szykuje się z boku: już wtedy, gdy plik wisi nad notchem, a nie w chwili, gdy go puszczasz.
enum Ikona {
    private static var gotowe: [String: Widok] = [:]
    @discardableResult static func zBoku(_ sciezka: String) -> Widok {
        if let w = gotowe[sciezka] { return w }
        if gotowe.count > 7 { gotowe = [:] }
        let w = Widok { zrob(sciezka, 64) }; gotowe[sciezka] = w
        return w
    }
    static func pliku(_ sciezka: String) -> CGImage? { let w = zBoku(sciezka); return w.gotowe ? w.obraz : zrob(sciezka, 64) }
    private static func zrob(_ sciezka: String, _ rozmiar: CGFloat) -> CGImage? {
        guard !sciezka.isEmpty else { return nil }
        let i = NSWorkspace.shared.icon(forFile: sciezka)
        var r = CGRect(x: 0, y: 0, width: rozmiar, height: rozmiar)
        return i.cgImage(forProposedRect: &r, context: nil, hints: [.ctm: NSAffineTransform(transform: AffineTransform(scale: 2))])
    }
}
