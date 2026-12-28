// Praca agentów z bliska. Każdy agent patrzy własnym okiem: na białku leży to, co ma teraz przed sobą, czyli strona, plik albo obrazek.
// Mrugnięcie to nowy krok; za zamkniętą powieką zmienia się widok. Podgląd leży pod słowami Sowy: gdy ona mówi, oko wraca do ucha notcha.

import AppKit

final class Widok {
    private(set) var obraz: CGImage?, gotowe = false
    init(_ praca: @escaping () -> CGImage?) { Zdjecie.zBoku(praca) { self.obraz = $0; self.gotowe = true } }
}

struct OkoAgenta {
    static let rozmiar = CGSize(width: 132, height: 92)
    static let male = CGSize(width: 58, height: 38)
    static let kremowy: [CGFloat] = [1, 0.976, 0.91]
    static let zamyka = 0.1, zamkniete = 0.03, otwiera = 0.17
    private static let zwrot: [(CGFloat, CGFloat)] = [(-0.7, 0.1), (0.5, -0.35), (0.1, 0.5), (-0.4, -0.3), (0.8, 0.2), (-0.1, 0)]

    let numer: Int
    var nazwa = ""
    private(set) var kroki: [String] = []      // od najstarszego, najwyżej cztery
    private(set) var ile = 0                   // który to krok od początku pracy
    private(set) var etapy: [String] = [], etap = 0
    private(set) var krokOd = -Double.infinity
    private(set) var etapOd = -Double.infinity
    private var licznik = Przejscie(0, okres: 0.44, tlumienie: 0.9)
    private var klucz = ""
    private var czeka: Widok?
    private var widok: CGImage?
    private var poprzedni: CGImage?
    private var zmiana = -Double.infinity      // zamknięta powieka, za którą zmienia się widok
    private var mrug = -Double.infinity
    private var zrenica = Przejscie(0, okres: 0.62, tlumienie: 0.84)
    private let poczatek: Double

    init(_ numer: Int, _ teraz: Double) { self.numer = numer; poczatek = teraz }

    var maPlan: Bool { !etapy.isEmpty }
    var naglowek: String { maPlan ? etapy[etap] : kroki.last ?? tr("Zaczyna pracę") }
    var naglowekOd: Double { maPlan ? etapOd : krokOd }

    mutating func przyjmij(_ w: [String: Any], _ teraz: Double) {
        // Obok oka mieszczą się dwa wiersze, więc z długiego opisu strony i tak widać tylko początek.
        func krotko(_ t: String) -> String { String(t.prefix(200)) }
        nazwa = krotko(w["nazwa"] as? String ?? nazwa)
        let przed = naglowek, mialPlan = maPlan
        if let nowe = w["etapy"] as? [String], !nowe.isEmpty { etapy = nowe.prefix(8).map(krotko); etap = min(max(0, w["etap"] as? Int ?? 0), etapy.count - 1) }
        let nowe = (w["kroki"] as? [String] ?? []).suffix(4).map(krotko), numer = w["ile"] as? Int ?? nowe.count
        if numer != ile || nowe != kroki {
            // Pierwszy obraz pracy jest gotowy od razu, dopiero następne kroki wjeżdżają na oczach.
            if ile == 0 { licznik = Przejscie(CGFloat(numer), okres: 0.44, tlumienie: 0.9) } else { licznik.idz(do: CGFloat(numer), teraz) }
            if numer > ile, ile > 0 { mrugnij(teraz) }
            kroki = nowe; ile = numer; krokOd = teraz
        }
        if naglowek != przed || maPlan != mialPlan { etapOd = teraz }

        let obraz = w["obraz"] as? String ?? "", tekst = w["tekst"] as? String ?? ""
        let nowy = obraz.isEmpty ? tekst : obraz
        guard !nowy.isEmpty, nowy != klucz else { return }
        klucz = nowy; czeka = Widok { obraz.isEmpty ? Self.kartka(tekst) : Self.wczytaj(obraz) }
        odbierz(teraz)
    }

    // Strona, plik albo kartka szykuje się na drugim wątku. Do tego czasu agent patrzy na to, co miał przed sobą.
    mutating func odbierz(_ teraz: Double) {
        guard let w = czeka, w.gotowe else { return }
        czeka = nil
        guard let gotowy = w.obraz else { klucz = ""; return }
        if widok == nil {
            zrenica.idz(do: 1, max(teraz, poczatek + 0.5)) // najpierw oko się otwiera, a dopiero potem coś w nim widać
            zmiana = max(teraz, poczatek + 0.5) - Self.zamyka
        } else {
            poprzedni = pokazywany(teraz)
            mrugnij(teraz)
            zmiana = mrug
        }
        widok = gotowy
    }

    // Krok i jego widok przychodzą tuż po sobie: to jedno mrugnięcie, nie dwa.
    private mutating func mrugnij(_ teraz: Double) {
        if teraz - mrug > Self.zamyka + Self.zamkniete + Self.otwiera { mrug = teraz }
        else if teraz - mrug > Self.zamyka { mrug = teraz - Self.zamyka * Double(1 - powieka(teraz)) }
    }

    // 1 to oko otwarte, 0 zamknięte.
    func powieka(_ teraz: Double, spokojnie: Bool = false) -> CGFloat {
        let t = teraz - mrug
        guard !spokojnie, t >= 0 else { return 1 }
        if t < Self.zamyka { return 1 - gladko(CGFloat(t / Self.zamyka)) }
        return gladko(CGFloat((t - Self.zamyka - Self.zamkniete) / Self.otwiera))
    }

    func pokazywany(_ teraz: Double, spokojnie: Bool = false) -> CGImage? {
        spokojnie || teraz >= zmiana + Self.zamyka ? widok : poprzedni
    }

    private static func wczytaj(_ plik: String) -> CGImage? {
        guard let zrodlo = CGImageSourceCreateWithURL(URL(fileURLWithPath: plik) as CFURL, nil),
              let o = CGImageSourceCreateImageAtIndex(zrodlo, 0, [kCGImageSourceShouldCacheImmediately: true] as CFDictionary) else { return nil }
        let w = CGFloat(max(1, o.width)), h = CGFloat(max(1, o.height)), s = max(rozmiar.width / w, rozmiar.height / h)
        return Zdjecie.zloz(o, CGSize(width: w * s, height: h * s)) ?? o
    }

    // Tekst leży na białku oka jak kartka przed agentem. Raz złożony jest zwykłym obrazem, więc dalej nie kosztuje nic.
    static func kartka(_ tekst: String) -> CGImage? {
        let skala: CGFloat = 2, szer = rozmiar.width, brzeg: CGFloat = 10
        let akapit = NSMutableParagraphStyle()
        akapit.lineBreakMode = .byWordWrapping; akapit.lineSpacing = 1.5
        let napis = NSAttributedString(string: String(tekst.prefix(1200)), attributes: [
            .font: NSFont.systemFont(ofSize: 8.5, weight: .medium), .paragraphStyle: akapit, .foregroundColor: NSColor(white: 0.1, alpha: 1)])
        let miejsce = CGSize(width: szer - 2 * brzeg, height: .greatestFiniteMagnitude)
        let wys = min(rozmiar.height * 4, max(rozmiar.height, ceil(napis.boundingRect(with: miejsce, options: .usesLineFragmentOrigin).height) + 2 * brzeg))
        guard let c = CGContext(data: nil, width: Int(szer * skala), height: Int(wys * skala), bitsPerComponent: 8, bytesPerRow: 0,
                                space: Zdjecie.barwy, bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue) else { return nil }
        c.setFillColor(red: kremowy[0], green: kremowy[1], blue: kremowy[2], alpha: 1)
        c.fill(CGRect(x: 0, y: 0, width: szer * skala, height: wys * skala))
        c.translateBy(x: 0, y: wys * skala); c.scaleBy(x: skala, y: -skala)
        NSGraphicsContext.saveGraphicsState()
        defer { NSGraphicsContext.restoreGraphicsState() }
        NSGraphicsContext.current = NSGraphicsContext(cgContext: c, flipped: true)
        napis.draw(with: CGRect(x: brzeg, y: brzeg, width: miejsce.width, height: wys - brzeg), options: .usesLineFragmentOrigin)
        return c.makeImage()
    }

    // Długiej strony nie widać naraz, więc spojrzenie zjeżdża po niej w tempie czytania i zostaje na dole.
    private func przesuniecie(_ obraz: CGImage, w r: CGRect, _ teraz: Double, spokojnie: Bool) -> (wysokosc: CGFloat, y: CGFloat) {
        let wys = r.width * CGFloat(obraz.height) / CGFloat(max(1, obraz.width)), nadmiar = wys - r.height
        guard nadmiar > 0, !spokojnie else { return (wys, 0) }
        let trwa = Double(nadmiar) / 13
        return (wys, nadmiar * gladko(CGFloat((teraz - zmiana - 1.2) / trwa)))
    }

    // Do kiedy coś się rusza szybciej niż oddech.
    func ruchDo(_ teraz: Double) -> Double {
        guard let widok, czeka == nil else { return .infinity } // rozgląda się, dopóki nic nie widzi, i czeka na to, co zaraz zobaczy
        let nadmiar = max(0, Self.rozmiar.width * CGFloat(widok.height) / CGFloat(max(1, widok.width)) - Self.rozmiar.height)
        return max(zmiana + 1.3 + Double(nadmiar) / 13, mrug + 0.4, krokOd + 1.8, etapOd + 1.8, poczatek + 2.6)
    }

    // Wiersz z krokiem: najnowszy na górze, starsze opadają i gasną. pomin: pierwszy jest już w nagłówku.
    func wiersze(_ teraz: Double, pomin: Int, spokojnie: Bool) -> [(tekst: String, y: CGFloat, jasnosc: CGFloat)] {
        let w = licznik.wartosc(teraz, spokojnie: spokojnie)
        return kroki.indices.reversed().map { i in
            let d = w - CGFloat(ile - (kroki.count - 1 - i)) - CGFloat(pomin) // ile kroków temu
            let jasnosc = d < 0 ? 0.72 * max(0, 1 + 1.4 * d) : d < 1 ? miedzy(0.72, 0.4, d) : max(0, 0.4 * (1 - 1.3 * (d - 1)))
            return (kroki[i], 18 * d, jasnosc) // równe odstępy także w ruchu: wiersze nigdy na siebie nie nachodzą
        }
    }

    private static func rosnie(_ u: CGFloat) -> CGFloat { min(1.03, max(0, (u - 0.3) / 0.7)) }

    // Gdzie jest oko w drodze. Najpierw spada, potem skręca na swoje miejsce: jak kropla, która oderwała się od notcha.
    func pole(ucho: CGPoint, na r: CGRect, u: CGFloat, teraz: Double, spokojnie: Bool) -> CGRect {
        let z = min(1.02, max(0, zrenica.wartosc(teraz, spokojnie: spokojnie))), srodek = CGPoint(x: r.midX, y: r.midY), zakret = CGPoint(x: ucho.x + 5, y: srodek.y)
        let l = min(1, max(0, u)), p = pomiedzy(pomiedzy(ucho, zakret, l), pomiedzy(zakret, srodek, l), l), rosnie = Self.rosnie(u), kolo = min(58, r.height * 0.84)
        let naciag = 0.5 * sin(.pi * l) * (1 - min(1, rosnie))
        let szer = miedzy(4.5, miedzy(kolo, r.width, z), rosnie) * (1 - 0.35 * naciag), wys = miedzy(4.5, miedzy(kolo, r.height, z), rosnie) * (1 + naciag)
        return CGRect(x: p.x - szer / 2, y: p.y - wys / 2, width: szer, height: wys)
    }

    // u: 0 oko siedzi w uchu notcha jako kropka, 1 jest na swoim miejscu.
    // zmruzone: 1 zaraz po schowaniu; oko najpierw się zamyka, a dopiero wtedy wraca, więc nie leży na słowach, które je zasłaniają.
    func narysuj(w c: CGContext, ucho: CGPoint, na r: CGRect, u: CGFloat, zmruzone: CGFloat = 0, teraz: Double, spokojnie: Bool) {
        guard u > 0.002 else { return }
        let z = min(1.02, max(0, zrenica.wartosc(teraz, spokojnie: spokojnie))), rosnie = Self.rosnie(u)
        let pole = pole(ucho: ucho, na: r, u: u, teraz: teraz, spokojnie: spokojnie), p = CGPoint(x: pole.midX, y: pole.midY), szer = pole.width, wys = pole.height
        let rog = min(szer, wys) / 2 * (1 - min(1, z)) + min(r.height * 0.18, min(szer, wys) / 2) * min(1, z)
        let ksztalt = CGPath(roundedRect: pole, cornerWidth: rog, cornerHeight: rog, transform: nil)
        let otwarte = min(powieka(teraz, spokojnie: spokojnie), 1 - zmruzone * gladko((rosnie - 0.08) / 0.25))

        c.saveGState()
        defer { c.restoreGState() }
        if otwarte < 0.999 {
            // Powieki schodzą się łukiem. Zamknięte oko to wąska jasna szparka, a nie dziura w wyspie.
            // Im szerzej otwarte, tym bardziej łuk przypomina kształt samego oka, więc na końcu nic nie przeskakuje.
            let h = max(1.1, pole.height / 2 * otwarte), n = miedzy(2, miedzy(2, 7, min(1, z)), otwarte * otwarte)
            let powieki = CGMutablePath()
            for i in 0...96 {
                let kat = CGFloat(i) / 96 * 2 * .pi, co = cos(kat), si = sin(kat)
                let q = CGPoint(x: pole.midX + (pole.width / 2 + 0.5) * (co < 0 ? -1 : 1) * pow(abs(co), 2 / n),
                                y: pole.midY + h * (si < 0 ? -1 : 1) * pow(abs(si), 2 / n))
                if i == 0 { powieki.move(to: q) } else { powieki.addLine(to: q) }
            }
            powieki.closeSubpath()
            c.addPath(powieki); c.clip()
        }
        c.addPath(ksztalt); c.clip()
        let k = min(1, rosnie * 3)
        c.setFillColor(red: 1, green: miedzy(1, Self.kremowy[1], k), blue: miedzy(1, Self.kremowy[2], k), alpha: 1)
        c.fill(pole)
        guard rosnie > 0.05 else { return }

        // Dopóki nic nie widzi, rozgląda się. Gdy coś zobaczy, źrenica rozszerza się na całe oko.
        let krok = 0.62, i = Int(max(0, teraz - poczatek) / krok), t = gladko(CGFloat((max(0, teraz - poczatek) - Double(i) * krok) / 0.2))
        let s0 = Self.zwrot[i % Self.zwrot.count], s1 = Self.zwrot[(i + 1) % Self.zwrot.count]
        let luz = spokojnie ? 0 : (1 - min(1, z)) * min(szer, wys) * 0.17
        let zr = CGPoint(x: p.x + luz * miedzy(s0.0, s1.0, t), y: p.y + luz * miedzy(s0.1, s1.1, t))
        let promien = miedzy(min(szer, wys) * 0.23, hypot(szer, wys) / 2 + 2, max(0, z))
        let kolko = CGRect(x: zr.x - promien, y: zr.y - promien, width: 2 * promien, height: 2 * promien)
        c.setFillColor(gray: 0, alpha: widok == nil ? 1 : 1 - gladko((z - 0.55) / 0.25)) // obraz zakrywa czerń, więc na brzegu nie zostaje obwódka
        c.fillEllipse(in: kolko)
        if z < 0.98 {
            let b = promien * 0.3
            c.setFillColor(gray: 1, alpha: 1 - gladko(z * 2.4))
            c.fillEllipse(in: CGRect(x: zr.x + promien * 0.22, y: zr.y - promien * 0.6, width: b * 2, height: b * 2))
        }
        if let obraz = pokazywany(teraz, spokojnie: spokojnie), z > 0.05 {
            c.saveGState()
            c.addEllipse(in: kolko); c.clip()
            c.setAlpha(gladko((z - 0.05) / 0.5) * gladko((rosnie - 0.22) / 0.2)) // kropla, która leci do ucha, jest już zwykłym światłem, a nie pomniejszonym obrazkiem
            c.interpolationQuality = .high
            var (h, y) = przesuniecie(obraz, w: pole, teraz, spokojnie: spokojnie)
            var x = pole.minX, w = pole.width
            if h < pole.height { w *= pole.height / h; h = pole.height; x = pole.midX - w / 2; y = 0 }
            c.translateBy(x: x, y: pole.minY - y + h); c.scaleBy(x: 1, y: -1)
            c.draw(obraz, in: CGRect(x: 0, y: 0, width: w, height: h))
            c.restoreGState()
        }
        c.addPath(ksztalt) // ciemna strona nie zlewa się z wyspą
        c.setStrokeColor(gray: 1, alpha: 0.2 * min(1, max(0, z))); c.setLineWidth(1.3)
        c.strokePath()
    }
}

struct Podglad {
    static let powrot = 0.45
    // Agent na swoim miejscu. Gdy inny skończy, ten się przesuwa i rośnie, a jego słowa zmieniają się tam, gdzie stały: nic nie przeskakuje.
    struct Rzad {
        var oko: OkoAgenta, y: Spr, w: Spr, h: Spr, a: Spr, nazwa: Podmiana, co: Podmiana, linie: [String] = [], dawne: [String] = [], nizej = Spr(0, Tempo.ruch), odchodzi = false, kol: F = 0
        var pole: CGRect { CGRect(x: Dziupla.pracaW / 2 - Napisy.odstep - w.x, y: 37 + y.x, width: w.x, height: h.x) }
        var stoi: Bool { y.stoi && w.stoi && h.stoi && a.stoi && nazwa.stoi && co.stoi && nizej.stoi }
    }
    private(set) var rzedy: [Rzad] = [], sam = Spr(0, Tempo.wchodzi) // sam: jeden agent ma miejsce na swoje kroki i etapy
    private(set) var oczy: [OkoAgenta] = []
    private(set) var widac = false
    private(set) var koniec: Double?
    private var wyjscie = Przejscie(0, okres: 0.5, tlumienie: 0.93)
    private var zmiana = -Double.infinity, ileOczu = 0

    mutating func przyjmij(_ agenci: [[String: Any]], _ teraz: Double) {
        let numery = agenci.compactMap { $0["numer"] as? Int }
        guard !numery.isEmpty else { koniec = koniec ?? teraz; return }
        koniec = nil
        oczy = agenci.prefix(4).compactMap { w in
            guard let numer = w["numer"] as? Int else { return nil }
            var oko = oczy.first { $0.numer == numer } ?? OkoAgenta(numer, teraz)
            oko.przyjmij(w, teraz)
            return oko
        }
    }

    var rusza: Bool { !sam.stoi || rzedy.contains { !$0.stoi } }
    mutating func odbierz(_ teraz: Double) { for i in oczy.indices { oczy[i].odbierz(teraz) } }
    mutating func krok(_ d: F, widac: Bool) {
        let jeden = oczy.count < 2, r = jeden ? OkoAgenta.rozmiar : OkoAgenta.male, kol = Dziupla.pracaW - 44 - r.width - 18
        // Najpierw znika to, co odchodzi, potem przesuwa się to, co zostaje, a na końcu wchodzi nowe: nigdy dwie rzeczy w jednym miejscu.
        for j in rzedy.indices where !oczy.contains(where: { $0.numer == rzedy[j].oko.numer }) { rzedy[j].odchodzi = true }
        let robiMiejsce = widac && rzedy.contains { $0.odchodzi && $0.a.x > 0.04 }
        let ciasno = widac && (robiMiejsce || !jeden && sam.x > 0.04 || rzedy.contains { !$0.odchodzi && $0.a.x > 0.5 && abs($0.h.x - r.height) > 4 })
        for (i, oko) in oczy.enumerated() {
            let y = F(i) * (r.height + 8), co = jeden ? oko.naglowek : oko.kroki.last ?? oko.naglowek
            let j = rzedy.firstIndex { $0.oko.numer == oko.numer && !$0.odchodzi } ?? {
                rzedy.append(Rzad(oko: oko, y: Spr(y, Tempo.ruch), w: Spr(r.width, Tempo.ruch), h: Spr(r.height, Tempo.ruch), a: Spr(0, Tempo.wchodzi), nazwa: Podmiana(oko.nazwa), co: Podmiana("")))
                return rzedy.count - 1
            }()
            if rzedy[j].co.t != co || rzedy[j].kol != kol {
                rzedy[j].kol = kol
                rzedy[j].dawne = rzedy[j].linie
                rzedy[j].linie = jeden ? Napisy.naglowek(co, Napisy.pismo(16, .medium), kol).components(separatedBy: "\n") : [Napisy.skroc(co, do: kol, Napisy.pismo(16, .medium))]
            }
            rzedy[j].oko = oko; rzedy[j].nazwa.na(oko.nazwa); rzedy[j].co.na(co)
            if !robiMiejsce { rzedy[j].y.cel = y; rzedy[j].w.cel = r.width; rzedy[j].h.cel = r.height }
            rzedy[j].nizej.cel = 19 * F(rzedy[j].linie.count - 1)
        }
        let kroki = jeden && !ciasno; sam.tempo(kroki ? Tempo.wchodzi : Tempo.schodzi); sam.cel = kroki ? 1 : 0; sam.krok(d)
        for j in rzedy.indices {
            let nie = rzedy[j].odchodzi || ciasno && rzedy[j].a.x < 0.01
            rzedy[j].a.tempo(nie ? Tempo.schodzi : Tempo.wchodzi); rzedy[j].a.cel = nie ? 0 : 1
            rzedy[j].y.krok(d); rzedy[j].w.krok(d); rzedy[j].h.krok(d); rzedy[j].a.krok(d); rzedy[j].nizej.krok(d); rzedy[j].nazwa.krok(d); rzedy[j].co.krok(d)
            if !widac { // schowany podgląd nie ma po co jechać: gdy wróci, wszystko już stoi na miejscu
                rzedy[j].y.skok(rzedy[j].y.cel); rzedy[j].w.skok(rzedy[j].w.cel); rzedy[j].h.skok(rzedy[j].h.cel); rzedy[j].a.skok(rzedy[j].a.cel); rzedy[j].nizej.skok(rzedy[j].nizej.cel)
            }
        }
        if !widac { sam.skok(sam.cel) }
        rzedy.removeAll { $0.odchodzi && $0.a.x < 0.01 }
    }

    mutating func pokaz(_ nowy: Bool, _ teraz: Double) {
        guard nowy != widac else { return }
        widac = nowy; zmiana = teraz; if nowy { ileOczu = oczy.count } // kolejność jest ustalona na cały lot, nawet gdy któryś agent właśnie skończy
        wyjscie.okres = nowy ? 0.5 : 0.36 // wychodzi po kolei i bez pośpiechu, ustępuje od razu
        wyjscie.idz(do: nowy ? 1 : 0, teraz)
    }

    // Kilka oczu spada po kolei, a nie jednym rzędem. Pierwsze leci to, które ma najdalej: gdy następne skręca na swoje miejsce, tamtego już tam nie ma.
    func wyszlo(_ i: Int, _ teraz: Double, spokojnie: Bool = false) -> CGFloat {
        wyjscie.wartosc(widac ? teraz - 0.07 * Double(max(0, ileOczu - 1 - i)) : teraz, spokojnie: spokojnie)
    }
    // Pole, które zajmują oczy wracające do ucha: wyspa zamyka się za nimi, a nie przed nimi.
    func wDrodze(_ teraz: Double, ucho: (Int) -> CGPoint) -> CGRect? {
        guard !widac, !Spr.spokojnie else { return nil }
        return rzedy.indices.filter { rzedy[$0].a.x > 0.1 && wyszlo($0, teraz) > 0.02 }.map { rzedy[$0].oko.pole(ucho: ucho(rzedy[$0].oko.numer), na: rzedy[$0].pole, u: wyszlo($0, teraz), teraz: teraz, spokojnie: false) }.reduce(nil) { $0?.union($1) ?? $1 }
    }

    // Ile oka tego agenta jest poza uchem notcha. W uchu zastępuje je zwykłe światło.
    func naZewnatrz(_ numer: Int, _ teraz: Double) -> CGFloat { rzedy.firstIndex { $0.oko.numer == numer }.map { wyszlo($0, teraz, spokojnie: Spr.spokojnie) } ?? 0 }

    func zmruzone(_ teraz: Double) -> CGFloat {
        let t = gladko(CGFloat((teraz - zmiana) / 0.09))
        return widac ? 1 - t : t
    }

    func ruchDo(_ teraz: Double) -> Double { max(zmiana + 1.4, oczy.map { $0.ruchDo(teraz) }.max() ?? 0) }

    var wysokosc: CGFloat {
        oczy.count < 2 ? OkoAgenta.rozmiar.height : CGFloat(oczy.count) * OkoAgenta.male.height + CGFloat(oczy.count - 1) * 8
    }

    func miejsce(_ i: Int, szerokosc: CGFloat, gora: CGFloat) -> CGRect {
        let r = oczy.count < 2 ? OkoAgenta.rozmiar : OkoAgenta.male
        return CGRect(x: szerokosc - Napisy.odstep - r.width, y: gora + CGFloat(i) * (r.height + 8), width: r.width, height: r.height)
    }
}
