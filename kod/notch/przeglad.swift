// Sprawdzian ruchu. Przechodzi scenę klatka po klatce i szuka tego, czego nie widać na pojedynczym zrzucie: dwóch napisów na sobie, napisu,
// który wyskoczył albo zniknął w jednej klatce, przeskoczył w inne miejsce albo wystaje poza wyspę. Nie otwiera żadnego okna.

import AppKit

@MainActor
func przeglad(_ scena: [[String: Any]], doKonca: Double, fps: Double = 60, notch: CGSize = CGSize(width: 190, height: 32), _ przygotuj: (Dziupla) -> Void = { _ in }) -> [String] {
    let t0 = 1000.0, d = Dziupla(notch: notch), W: CGFloat = 900, H: CGFloat = 720
    d.guzik = { co in
        switch co { case .mikrofon: d.mikrofon.kliknij(); case .kamera: d.kamera.kliknij(); case .rozmowa: d.rozmowa.kliknij() }
    }
    przygotuj(d)
    var zostalo = scena.sorted { ($0["po"] as? Double ?? 0) < ($1["po"] as? Double ?? 0) }[...], bylaTasma: CGFloat = 0, przedtem: [Zapis.Napis] = [], znakiPrzedtem: [Zapis.Znak] = [], pedy: [String: CGFloat] = [:], tlo: [String: CGFloat] = [:], krawedz = notch.height, bok = notch.width / 2, pedKrawedzi: CGFloat = 0, usterki: [String] = [], bylo = Set<String>()
    func usterka(_ t: Double, _ co: String) { if bylo.insert(co).inserted { usterki.append(String(format: "%.2f s: ", t) + co) } }
    // CZASY=100: zgłasza też wiadomość albo klatkę, która trwała dłużej niż 100 ms. Tylko na życzenie, bo na zajętym komputerze czas kłamie.
    let najdluzej = Double(ProcessInfo.processInfo.environment["CZASY"] ?? "") ?? .infinity
    func zmierz(_ t: Double, _ co: String, _ rob: () -> Void) {
        let od = CACurrentMediaTime(); rob(); let ms = (CACurrentMediaTime() - od) * 1000
        if ms > najdluzej { usterka(t, String(format: "%@ trwa %.0f ms", co, ms)) }
    }
    d.krok(do: t0)
    guard let c = CGContext(data: nil, width: Int(W), height: Int(H), bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return ["Brak miejsca na obraz."] }
    c.translateBy(x: W / 2, y: H); c.scaleBy(x: 1, y: -1)
    let uklad = c.ctm.inverted(), wiersz = c.bytesPerRow, piksele = c.data!.assumingMemoryBound(to: UInt8.self), pusto = [UInt8](repeating: 0, count: wiersz)
    // W oknie odświeża się tylko obszar wyspy, więc to, co wyszłoby poza niego, zostałoby na ekranie jako ślad.
    func pozaObszarem(_ o: CGRect) -> CGPoint? {
        for y in 0..<Int(H) {
            let w = piksele + y * wiersz, wSrodku = CGFloat(y) >= o.minY && CGFloat(y) < o.maxY
            let odcinki = wSrodku ? [0..<max(0, Int(o.minX) * 4), min(wiersz, Int(o.maxX) * 4)..<Int(W) * 4] : [0..<Int(W) * 4]
            for q in odcinki where !q.isEmpty && memcmp(w + q.lowerBound, pusto, q.count) != 0 {
                return CGPoint(x: CGFloat(q.first { w[$0] != 0 }! / 4) - W / 2, y: CGFloat(y))
            }
        }
        return nil
    }
    Pedzel.zapis = Zapis()
    defer { Pedzel.zapis = nil }
    for n in 0...Int(doKonca * fps) {
        let po = Double(n) / fps
        var maja: [String] = []
        while let m = zostalo.first, (m["po"] as? Double ?? 0) <= po {
            zostalo = zostalo.dropFirst()
            switch m["t"] as? String ?? "" {
            case "mysz": d.rusz(CGFloat(m["x"] as? Double ?? 0), CGFloat(m["y"] as? Double ?? 0))
            case "nacisnij": d.wcisnij()
            case "pusc": d.pusc()
            case "niesie": d.wlecze = m["v"] as? Bool ?? true
            case "upusc": d.upusc(Ikona.pliku(m["plik"] as? String ?? ""))
            case "klik": d.klik(m["co"] as! Rzecz)
            case "ma": maja.append(m["tekst"] as? String ?? "") // to ma być teraz widać: stan, który nic nie rysuje, niczego też nie sprawdza
            default: zmierz(po, "wiadomość \(m["t"] ?? "") \(m["rodzaj"] ?? "")") { d.przyjmij(m) }
            }
        }
        zmierz(po, "krok") { d.krok(do: t0 + po) }
        let zapis = Zapis(); Pedzel.zapis = zapis
        memset(piksele, 0, wiersz * Int(H))
        c.saveGState(); zmierz(po, "klatka") { d.rysuj(c, cien: false) }; c.restoreGState()
        if let p = pozaObszarem(d.obszar.offsetBy(dx: W / 2, dy: 0).intersection(CGRect(x: (W - Rysownik.miejsce.width) / 2, y: 0, width: Rysownik.miejsce.width, height: Rysownik.miejsce.height)).integral) { usterka(po, "coś wychodzi poza obszar, który okno odświeża (przy \(Int(p.x)),\(Int(p.y)))") }
        Pedzel.zapis = Zapis() // obrazek tego, co schodzi, też ma wiedzieć, co na nim jest napisane
        let teraz = zapis.napisy.map { n -> Zapis.Napis in var q = n; q.t = q.t.trimmingCharacters(in: .whitespaces); q.pole = q.pole.applying(uklad); return q }, widac = teraz.filter { $0.a > 0.25 && $0.pole.width > 3 }, ledwo = teraz.filter { $0.a > 0.12 && $0.pole.width > 3 }
        for t in maja where !widac.contains(where: { $0.a > 0.5 && (t.isEmpty || $0.t.contains(t)) }) { usterka(po, t.isEmpty ? "nic nie widać" : "nie widać „\(t)”") }
        for (i, a) in ledwo.enumerated() { // nawet ledwo widoczny napis pod innym napisem wygląda jak brud
            for b in ledwo[(i + 1)...] {
                let q = a.pole.insetBy(dx: 1, dy: 1).intersection(b.pole.insetBy(dx: 1, dy: 1))
                if q.isNull || q.width < 2 || q.height < 2 || a.t == b.t && abs(a.pole.midX - b.pole.midX) < 4 && abs(a.pole.midY - b.pole.midY) < 4 { continue }
                usterka(po, "„\(a.t)” leży na „\(b.t)”")
            }
            if d.plyn.stoi, d.W.stoi, a.pole.minX < -d.W.x / 2 + 6 || a.pole.maxX > d.W.x / 2 - 6 || a.pole.maxY > d.plyn.cel - 3, !d.tnie { usterka(po, "„\(a.t)” wystaje poza wyspę") }
        }
        // Znaki bez liter też mają swoje miejsca: głos, światła, księżyc minutnika, oczy i przyciski.
        // Tego, co jest pod krawędzią albo za samym notchem, nie widać.
        let znaki = zapis.znaki.map { Zapis.Znak(t: $0.t, pole: $0.pole.applying(uklad), a: $0.a) }.filter { q in q.pole.midY < d.plyn.h.x - 3 && abs(q.pole.midX) < d.W.x / 2 && !(q.pole.maxY < notch.height + 2 && abs(q.pole.midX) < notch.width / 2 - 4) }, swiatlo = "światło", oczy = "oczy"
        for (i, a) in znaki.enumerated() where a.a > 0.2 {
            let srodek = a.pole.insetBy(dx: 0.5, dy: 0.5)
            for b in znaki[(i + 1)...] where b.a > 0.2 && b.t != a.t {
                let q = srodek.intersection(b.pole.insetBy(dx: 0.5, dy: 0.5))
                if q.isNull || q.width < 1 || q.height < 1 { continue }
                // Światło czekającego kroku zamienia się w jego kółko w tym samym punkcie.
                if a.t == swiatlo || b.t == swiatlo, a.t.hasPrefix("znaczek") || b.t.hasPrefix("znaczek"), hypot(a.pole.midX - b.pole.midX, a.pole.midY - b.pole.midY) < 2.5 { continue }
                usterka(po, "\(a.t) i \(b.t) są na sobie")
            }
            for b in teraz where b.a > 0.3 && a.a > 0.35 && srodek.insetBy(dx: 0.5, dy: 0.5).intersects(b.pole.insetBy(dx: 1, dy: 1)) {
                if a.t.hasPrefix("znak „") && abs(a.pole.midX - b.pole.midX) < 4 || a.t == "przycisk skrzydeł 3" && b.t == tr("Ustawienia") { continue } // to jego własne litery
                usterka(po, "\(a.t) jest na „\(b.t)”")
            }
        }
        // Mały iks i mikrofon stoją w tych samych rogach co przyciski skrzydeł, więc widać albo jedne, albo drugie.
        let prawy = d.guz[3].x + d.guz[3].w, skrzydlo = gladko((d.W.x / 2 - prawy + 30) / 40) * ogr(d.roz.x * 1.2 - 0.1)
        for (m, x) in [(ogr(d.maleX.x), d.W.x / 2 - 27), (ogr(d.maleM.x), d.W.x / 2 - 58)] where m > 0.15 && skrzydlo > 0.15 && x - 12 * m < prawy { usterka(po, "mały przycisk leży na „Ustawieniach”") }
        let bylaKrawedzZnakow = min(krawedz, d.plyn.h.x), bylBok = min(bok, d.W.x / 2)
        defer { znakiPrzedtem = znaki; bok = d.W.x / 2 }
        if Spr.spokojnie { continue } // z ograniczonym ruchem wszystko z założenia jest od razu na miejscu, więc zostaje pytanie, czy nic na sobie nie leży
        for a in znaki where a.t != swiatlo && a.t != oczy { // oczy wychodzą zza notcha, a światła gasną i zapalają się, gdzie chcą
            guard let p = znakiPrzedtem.first(where: { $0.t == a.t }) else { if a.a > 0.5, n > 0, a.pole.midY < bylaKrawedzZnakow - 6, abs(a.pole.midX) < bylBok - 8 { usterka(po, "\(a.t): wyskoczenie w jednej klatce") }; continue } // co odsłonił brzeg, to nie wyskoczyło
            if abs(p.a - a.a) > 0.45 + min(0.2, hypot(p.pole.midX - a.pole.midX, p.pole.midY - a.pole.midY) / 60) { usterka(po, String(format: "%@: mignięcie, jasność %.2f, potem %.2f", a.t, p.a, a.a)) }
        }
        for a in znakiPrzedtem where a.t != oczy && a.a > 0.35 && a.pole.midY < bylaKrawedzZnakow - 6 && abs(a.pole.midX) < bylBok - 8 && !znaki.contains(where: { $0.t == a.t && (a.t != swiatlo || $0.a > 0.1 && hypot($0.pole.midX - a.pole.midX, $0.pole.midY - a.pole.midY) < 60) }) { usterka(po, "\(a.t): zniknięcie w jednej klatce") }
        let tasma = abs(d.tasma.x - bylaTasma); bylaTasma = d.tasma.x
        // Ten sam napis w dwóch klatkach z rzędu: ma się przesuwać i ściemniać, a nie skakać. Słowo z dopisaną kropką to wciąż to samo słowo.
        func ten(_ a: Zapis.Napis, _ w: [Zapis.Napis]) -> [Zapis.Napis] {
            let te = w.filter { $0.t == a.t }
            if !te.isEmpty { return te }
            let k = klucz(a.t)
            if !k.isEmpty, let q = w.filter({ klucz($0.t) == k && abs($0.pole.midY - a.pole.midY) < 8 }).min(by: { abs($0.pole.minX - a.pole.minX) < abs($1.pole.minX - a.pole.minX) }), abs(q.pole.minX - a.pole.minX) < 40 { return [q] }
            return w.filter { q in // zdanie w stopce jedzie na taśmie, więc jego słowo szuka się tam, dokąd taśma pojechała
                let dx = abs(q.pole.minX - a.pole.minX)
                return klucz(q.t).prefix(2) == k.prefix(2) && (!k.isEmpty || q.t.prefix(2) == a.t.prefix(2)) && min(dx, abs(dx - tasma)) < 8 && abs(q.pole.midY - a.pole.midY) < 8
            }
        }
        func klucz(_ t: String) -> String { t.lowercased().filter { $0.isLetter || $0.isNumber } }
        // Liczba, która się przelicza, zmienia się w miejscu, a jej podpis robi jej wtedy miejsce. W zdaniu tak samo zmienia się słowo.
        func podmieniona(_ a: Zapis.Napis, _ w: [Zapis.Napis]) -> Bool { a.ruchoma || w.contains { (a.zmienna && $0.zmienna || a.swieza || $0.swieza) && $0.pole.insetBy(dx: -60, dy: -4).intersects(a.pole) && $0.t != a.t } }
        // Jak jasno jest tuż nad napisem i tuż pod nim: przycisk, który zmienia barwę w jednej klatce, razi tak samo jak napis, który wyskakuje.
        func obokNapisu(_ r: CGRect) -> CGFloat {
            let x0 = max(0, Int(r.minX + W / 2)), x1 = min(Int(W), Int(r.maxX + W / 2)), rzedy = [r.minY - 6, r.minY - 5, r.maxY + 4, r.maxY + 5].map { min(Int(H) - 1, max(0, Int($0))) }; guard x1 > x0 else { return 0 }
            var suma = 0
            for y in rzedy { for x in x0..<x1 { suma += Int(piksele[y * wiersz + x * 4 + 1]) } }
            return CGFloat(suma) / CGFloat((x1 - x0) * rzedy.count * 255)
        }
        // Co leży pod krawędzią, tego jeszcze nie widać, a tuż nad nią kładzie się mgła, gdy krawędź rusza.
        // Co stoi na krawędzi, jedzie tak szybko jak ona. Sama krawędź ruszy żwawo, ale też nie przeskoczy.
        let jedzie = abs(d.plyn.h.x - krawedz), bylaKrawedz = krawedz
        if jedzie - pedKrawedzi > 30 { usterka(po, "krawędź skoczyła o \(Int(jedzie)) pt") }
        krawedz = d.plyn.h.x; pedKrawedzi = jedzie
        var ped: [String: CGFloat] = [:], tla: [String: CGFloat] = [:]
        for a in widac where !a.ruchoma && ten(a, teraz).count == 1 {
            let p = ten(a, przedtem)
            if p.isEmpty ? podmieniona(a, przedtem) : a.zmienna && teraz.contains(where: { q in q.zmienna && ten(q, przedtem).isEmpty }) { continue }
            if p.isEmpty { if a.a > 0.55, !a.ucieta { usterka(po, "„\(a.t)” wyskoczył w jednej klatce") }; continue }
            guard p.count == 1 else { continue }
            let v = hypot(p[0].pole.minX - a.pole.minX, p[0].pole.midY - a.pole.midY)
            if v > 100, p[0].ucieta || a.ucieta { continue } // tamto właśnie zniknęło albo wyjechało za brzeg, a to jest drugie takie samo słowo z tego zdania
            if !p[0].ucieta { ped[a.t] = v } // ze słowa, które wjeżdża spod brzegu, widać dopiero kawałek, więc jego pęd mierzy się od następnej klatki
            tla[a.t] = obokNapisu(a.pole)
            if v < 2, jedzie < 4, !a.naTorze, let bylo = tlo[a.t], abs(bylo - tla[a.t]!) > 0.4 { usterka(po, String(format: "„%@” zmienił tło w jednej klatce: %.2f, potem %.2f", a.t, bylo, tla[a.t]!)) }
            if p[0].a > 0.25, let bylo = pedy[a.t], v - bylo > 9, abs(v - jedzie) > 3 { usterka(po, "„\(a.t)” skoczył o \(Int(v)) pt") }
            else if abs(p[0].a - a.a) > 0.45 { usterka(po, String(format: "„%@” mignął: jasność %.2f, potem %.2f", a.t, p[0].a, a.a)) }
        }
        pedy = ped; tlo = tla
        for a in przedtem where a.a > 0.55 && !a.ucieta && a.pole.midY < bylaKrawedz && ten(a, teraz).isEmpty && !podmieniona(a, teraz) { usterka(po, "„\(a.t)” zniknął w jednej klatce") }
        przedtem = teraz
    }
    return usterki
}
