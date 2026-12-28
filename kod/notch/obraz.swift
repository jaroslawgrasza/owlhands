// Jak notch wygląda. Rysuje dokładnie to, co policzyła Dziupla, i niczego sam nie zmienia, więc tę samą klatkę da się narysować w oknie,
// do pliku i do obrazka, który zaraz zejdzie.
//
// Kolejność jest zawsze ta sama: to, co schodzi, ślady świateł, treść, stopka, światła, mgła przy brzegu, a na wierzchu przyciski i oczy.

import AppKit

extension Dziupla {
    // Ile zajmuje wyspa razem z cieniem, w układzie ze środkiem na górnej krawędzi.
    var obszar: CGRect {
        let w = max(W.x, W.cel, 300) + 2 * Ksztalt.bark + 60, h = max(plyn.w(0), plyn.w(1), plyn.cel) + 56
        return CGRect(x: -w / 2, y: 0, width: w, height: h)
    }

    // cien: w oknie rzuca go karta graficzna (WidokNotcha), a w pliku rysujemy go sami. Liczony na procesorze kosztowałby połowę klatki.
    func rysuj(_ c: CGContext, cien: Bool = true) {
        guard widac.x > 0.01 else { return }
        c.setShouldSmoothFonts(false) // bez pogrubiania: pismo ma tę samą wagę w oknie, na obrazku, który schodzi, i w reszcie systemu
        let p = Pedzel(c), o = otwarcie, ksztalt = Ksztalt.obrys(W.x, plyn, rog), dziura = Ksztalt.notch(notch)
        p.a = ogr(widac.x)
        p.z {
            if cien { c.setShadow(offset: CGSize(width: 0, height: -(2 + 7 * o)), blur: 4 + 22 * o, color: CGColor(gray: 0, alpha: 0.10 + 0.30 * o)) }
            p.wypelnij(ksztalt, .czern(1))
        }
        p.z {
            c.addPath(ksztalt); c.clip()
            p.przesun(0, dy)
            for z in schodzi {
                z.rysuj(p) { [dy] q in [(q.minX, q.minY), (q.maxX, q.minY), (q.minX, q.maxY), (q.midX, q.maxY), (q.maxX, q.maxY)].allSatisfy { ksztalt.contains(CGPoint(x: $0.0, y: $0.1 + dy)) } }
            }
            for s in sw { s.smuga(p) } // ślady lecą za pismem: nad nim wyglądałyby jak przekreślenie
            rysujWarstwe(p, tresc)
            rysujStopke(p)
            rysujLot(p)
            rysujSwiatla(p)
            rysujPodglad(p)
            if maCofke { rysujCofke(p) }
            rysujMgle(p)
            rysujOczyAgentow(p)
            rysujSkrzydla(p)
        }
        // Sam notch jest zawsze czarny, a oczy i przyciski wychodzą zza niego.
        p.wypelnij(dziura, .czern(1))
        p.z {
            c.addPath(ksztalt); c.clip()
            let poza = CGMutablePath(); poza.addRect(CGRect(x: -900, y: -20, width: 1800, height: 1600)); poza.addPath(dziura)
            c.addPath(poza); c.clip(using: .evenOdd)
            p.przesun(0, dy); rysujOczy(p); rysujUcho(p)
        }
        p.z { p.kreska(.biel(0.05 + 0.11 * o), 0.65); c.addPath(ksztalt); c.strokePath() }
        // Brzeg wyspy łapie światło, gdy świetlik przelatuje obok.
        for s in sw where s.j.x > 0.12 && s.naZiemi.x > 0.5 && s.y.x > dol - 40 {
            p.z {
                p.a *= ogr(s.j.x) * 0.7
                c.addPath(ksztalt.copy(strokingWithWidth: 1, lineCap: .round, lineJoin: .round, miterLimit: 4)); c.clip()
                p.poswiata(s.x.x, s.y.x + dy, 46, Poswiata.jasna, 1)
            }
        }
        if let plik, !plik.polkniety, let ikona = plik.ikona {
            p.z {
                p.przesun(plik.x.x, plik.y.x + dy); p.skaluj(max(0.02, plik.s.x)); p.obraz(ikona, CGRect(x: -32, y: -32, width: 64, height: 64))
            }
        }
    }

    // Tu napis ma prawo wyjść poza widoczne pole, bo tnie go okno przewijania albo taśma w stopce.
    var tnie: Bool { tresc == .odp(odpNr) && (odp?.nadmiar ?? 0) > 0 || stopka == .slychac || stopka == .mysli }

    // ---------- warstwy ----------

    enum Warstwa { case wszystko, stopka, cofka, wiersz(F) }

    func rysujWarstwe(_ p: Pedzel, _ t: Tresc) { p.z { p.a *= doszla; rysujTresc(p, t) } }
    private func rysujTresc(_ p: Pedzel, _ t: Tresc) {
        switch t {
        case .slowa: rysujSlowa(p); if !krokPrzechodzi { rysujRobione(p) }
        case .praca: if !maPlan { rysujCytat(p) }; rysujKroki(p)
        case .odp: if let odp { rysujOdpowiedz(p, odp) }
        case .pyta: rysujPytanie(p)
        case .decyzja: rysujDecyzje(p)
        case .przerwane: let u = wchodzi(); p.z { p.a *= u; p.napis(tr("Przerwane"), Self.L, 47 + Tempo.skok * (1 - u), st: 16) }
        case .widget: if let widget { p.z { p.a *= wchodzi(); widget.rysuj(p, self) } }
        case .skrzydla: rysujRzedy(p)
        case .panel: rysujPanel(p)
        case .podglad, .nic: break
        }
    }

    // Obrazek tego, co właśnie stoi na wyspie. Bez oczu, świateł i przycisków w uchu: one nie schodzą, tylko przechodzą dalej.
    func migawka(_ co: Warstwa) -> Zejscie? {
        let pole = CGRect(x: -(W.x / 2).rounded(.up), y: 30, width: 2 * (W.x / 2).rounded(.up), height: (dol - 30).rounded(.up)), sk: F = 2
        guard pole.width > 60, pole.height > 6, widac.x > 0.5,
              let c = CGContext(data: nil, width: Int(pole.width * sk), height: Int(pole.height * sk), bitsPerComponent: 8, bytesPerRow: 0, space: Zdjecie.barwy, // te same barwy co okno: bez przeliczania w każdej klatce
                                bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue) else { return nil }
        c.translateBy(x: 0, y: pole.height * sk); c.scaleBy(x: sk, y: -sk); c.translateBy(x: -pole.minX, y: -pole.minY)
        c.setShouldSmoothFonts(false)
        let p = Pedzel(c), uklad = c.ctm.inverted(), zapis = Pedzel.zapis
        if zapis != nil { Pedzel.zapis = Zapis() }
        defer { Pedzel.zapis = zapis }
        switch co {
        case .wszystko: rysujWarstwe(p, tresc); rysujStopke(p)
        case .stopka: rysujStopke(p)
        case .cofka: rysujCofke(p)
        case .wiersz(let y): c.clip(to: CGRect(x: -260, y: y - 16, width: 520, height: 46)); rysujRzedy(p)
        }
        let pasy = Zejscie.pasy(c)
        guard let obraz = c.makeImage() else { return nil }
        let napisy = (Pedzel.zapis?.napisy ?? []).map { Zapis.Napis(t: $0.t, pole: $0.pole.applying(uklad).offsetBy(dx: -pole.minX, dy: -pole.minY), a: $0.a) }.filter { $0.pole.midY > 0 && $0.pole.midY < pole.height } // reszta wypadła poza obrazek
        return Zejscie(kawalki: pasy.compactMap { q in obraz.cropping(to: q).map { ($0, CGRect(x: pole.minX + q.minX / sk, y: pole.minY + q.minY / sk, width: q.width / sk, height: q.height / sk)) } }, pole: pole, napisy: napisy)
    }

    // Brzeg, który jeszcze jedzie, zasłania treść miękko, zamiast ciąć ją w pół litery.
    private func rysujMgle(_ p: Pedzel) {
        let dolem = min(30, abs(plyn.h.v) * 0.05), bokiem = min(24, abs(W.v) * 0.022), bok = W.x / 2 // im szybciej jedzie, tym grubsza: nic nie ciemnieje w jednej klatce
        if dolem > 1 { p.mgla(CGPoint(x: 0, y: dol - dolem - 5), CGPoint(x: 0, y: dol - 3)) }
        if bokiem > 1 { for s: F in [-1, 1] { p.mgla(CGPoint(x: s * (bok - bokiem - 4), y: 0), CGPoint(x: s * (bok - 3), y: 0)) } }
    }

    // ---------- oczy ----------

    private func rysujOczy(_ p: Pedzel) {
        guard !pozaWyspa else { return } // oko właśnie lata po ekranie jako kursor Sowy
        if blask > 0 { p.poswiata(ox.x, oy.x, 46, Poswiata.cieplo, 0.62 * gladko(blask)) }
        let b: F = mrug < 0.075 ? 1 - mrug / 0.075 : mrug < 0.17 ? (mrug - 0.075) / 0.095 : 1
        let l = ogr(pow[0].x), r = ogr(pow[1].x)
        p.z {
            p.przesun(ox.x, oy.x + 1.4 * min(l, r)); p.skaluj(os.x); p.c.rotate(by: obr.x); p.znak("oczy", -13, -6, 26, 13)
            let oczy = Oczy(wzrok: CGPoint(x: wx.x, y: wy.x), pytanie: ogr(pyta.x), zrenica: ogr(zr.x, 0.7, 1.5))
            p.z {
                p.c.scaleBy(x: 1, y: max(0.10, b * ot.x))
                for s: F in [-1, 1] { p.z { p.przesun(6.35 * s, 0); oczy.oko(w: p.c, strona: s, powieka: s < 0 ? l : r) } }
            }
            p.przesun(0, 4.2); p.skaluj(paszcza.x); p.przesun(0, -4.2)
            Oczy.dziob(w: p.c, otwarty: ogr(dz.x, 0, 1.3))
        }
    }

    // Prawe ucho notcha: głos, agenci, minutniki, światła zwiniętego planu i małe przyciski.
    private func rysujUcho(_ p: Pedzel) {
        let bok = W.x / 2, y = uchoY, o = otwarcie
        if aPaski.x > 0.01 {
            let u = gladko((bok - notch.width / 2 - 20) / 24) * ogr(aPaski.x) * (1 - ogr(maleM.x))
            if u > 0.01 { p.z { p.a *= u; p.paski(paskiX, y, glos.x, k: miedzy(0.86, 1, o), jasnosc: miedzy(0.62, 0.96, ogr(glos.x * 8))); p.znak("słupki głosu", paskiX, y - 9, 22, 18) } }
        }
        for a in agenci {
            let j = ogr(a.j.x + 0.5 * ogr(a.bl.x)) * ogr(a.j.x * 2)
            p.swiatlo(a.x.x, a.y.x, j, a.wRzedzie ? 0.9 : 0.80); p.znak("światło agenta \(a.nr)", a.x.x - 3, a.y.x - 3, 6, 6, j)
        }
        for q in zywe + gasnace where q.uj.x > 0.01 { p.z { p.a *= ogr(q.uj.x); q.rysujUcho(p, wRzedzie: q.naLiscie); p.znak("znak „\(q.klucz)”", q.ux.x - q.szerUcha / 2, q.uy.x - 7, q.szerUcha, 14) } }

        // Plan zwinięty do jednego kroku: zrobione są kropkami, następne czekają jako światła.
        if aZnaki.x > 0.01 {
            for (i, q) in znaki.enumerated() where q.zrobiony > 0.01 || q.teraz > 0.01 || q.swieci > 0.01 {
                p.z {
                    p.a *= ogr(aZnaki.x); p.przesun(znakX(i), y); p.znak("znaczek planu \(i)", -3, -3, 6, 6, max(q.zrobiony, q.teraz))
                    if q.swieci > 0.01 { p.swiatlo(0, 0, 0.28 * q.swieci, 0.86) } // światło czekającego kroku przechodzi w jego kółko
                    // Kółko, w którym właśnie skończyła się praca, ściąga się do kropki.
                    if q.teraz > 0.01 { p.z { p.a *= q.teraz; p.kreska(Barwa(r: 1, g: 0.90, b: 0.68, a: 0.9), 1.2); let r = miedzy(1.6, 2.6, q.teraz); p.c.strokeEllipse(in: CGRect(x: -r, y: -r, width: 2 * r, height: 2 * r)) } }
                    if q.zrobiony > 0.01 { p.kolo(0, 0, 1.7, Barwa(r: 1, g: 0.976, b: 0.91, a: 0.6 * q.zrobiony)) }
                }
            }
        }

        if maleX.x > 0.01 {
            p.z { p.a *= ogr(maleX.x); p.przesun(bok - 27, y); p.skaluj(ogr(maleX.x, 0, 1.1) * (wcis && trzymana == .x ? 0.92 : 1)); p.kolo(0, 0, 12, .biel(0.15 + 0.11 * najX.x)); p.iks(0, 0, 12, ramie: 3.7, 1.9); p.znak("mały iks", -12, -12, 24, 24) }
        }
        if maleM.x > 0.01 {
            p.z {
                p.a *= ogr(maleM.x); p.przesun(bok - 58, y); p.skaluj(ogr(maleM.x, 0, 1.1) * (wcis && trzymana == .mik ? 0.92 : 1)); p.kolo(0, 0, 12, .biel(0.15 + 0.11 * najM.x)); p.znak("mały mikrofon", -12, -12, 24, 24)
                if rozmowa.wl { p.skaluj(1.35); p.przesun(0, -6.2); Oczy.dziob(w: p.c, otwarty: max(0.45, ogr(dz.x))) } else { p.paski(-7.4, 0, mikrofon.wl ? max(0.6, poziom) : 0, k: 0.68) }
            }
        }
        if maleXS.x > 0.01 {
            let q = gdzieXS, y = q.y + ogr(yStopki - q.y, -6, 6)
            p.z { p.a *= ogr(maleXS.x); p.przesun(q.x, y); p.skaluj(ogr(maleXS.x, 0, 1.1) * (wcis && trzymana == .xs ? 0.92 : 1)); p.kolo(0, 0, 10.5, .biel(0.15 + 0.11 * najXS.x)); p.iks(0, 0, 10.5, ramie: 3.2, 1.7); p.znak("iks w stopce", -10.5, -10.5, 21, 21) }
        }
    }

    // ---------- skrzydła ----------

    // Przyciski odsłania brzeg wyspy, gdy koło nich przejeżdża: najpierw te przy notchu, na końcu skrajne. Zegarem jest sam brzeg, więc przycisk
    // nigdy nie wystaje poza wyspę, a przy zamykaniu gaśnie, zanim brzeg do niego dojedzie.
    private func rysujSkrzydla(_ p: Pedzel) {
        for (i, g) in guz.enumerated() {
            let skraj = i == 3 ? g.x + g.w : -g.x, strona: F = i == 3 ? 1 : -1, u = min(gladko((W.x / 2 - skraj + 30) / 40), ogr(aGuz[i].x))
            if u < 0.01 { continue }
            let n = naj[i].x, ik = i == 3 ? ogr(iks.x, -0.05, 1.08) : 0, sz = i == 3 ? miedzy(150, 46, ik) : 46, sx = g.x + g.w - sz / 2
            p.z {
                p.przesun(sx - strona * 9 * (1 - u), Self.gy + Self.gh / 2); p.skaluj(miedzy(0.88, 1, u) * (1 - 0.045 * wc[i].x) * (1 + 0.02 * n)); p.a *= u
                p.plyta(-sz / 2, -Self.gh / 2, sz, Self.gh, miedzy(14, 23, ik), .biel(0.13 + 0.08 * n + 0.05 * wc[i].x)); p.znak("przycisk skrzydeł \(i)", -sz / 2, -Self.gh / 2, sz, Self.gh)
                switch i {
                case 0:
                    let m = ogr(glos.x)
                    for (j, h) in Pedzel.profil.enumerated() { let hh = 3 + h * m * (1 + 0.12 * n); p.plyta(-10 + 5 * F(j) - 1.4, -hh / 2, 2.8, hh, 1.4, .biel(0.96)) }
                case 1: p.skaluj(1.62); Oczy(wzrok: CGPoint(x: wx.x * 0.7, y: wy.x * 0.7)).oko(w: p.c, strona: -1, powieka: ogr(okoK.x))
                case 2: let q = rozmowa.wl ? max(0.6, ogr(dz.x)) : 0.55 * ogr(n); p.skaluj(2.6); p.przesun(0, -5.5 - 1.55 * q); Oczy.dziob(w: p.c, otwarty: q)
                default:
                    let ix = miedzy(-sz / 2 + 29, 0, ik), ro = ogr(ik)
                    for s: F in [-1, 1] { // dwa suwaki skręcają się w iks
                        p.z {
                            p.przesun(ix, s * 5.4 * (1 - ro)); p.c.rotate(by: s * .pi / 4 * ik)
                            let l = miedzy(9.5, 7.6, ro), r = 1 - ro
                            p.kreska(.krem, miedzy(2.6, 2.4, ro)); p.c.move(to: CGPoint(x: -l, y: 0)); p.c.addLine(to: CGPoint(x: l, y: 0)); p.c.strokePath()
                            if r > 0.02 {
                                let gx = s * miedzy(4.2, -4.2, ogr(n))
                                p.kolo(gx, 0, 6.2 * r, Barwa(r: 0.15, g: 0.15, b: 0.15)); p.kolo(gx, 0, 4.7 * r, .krem); p.kolo(gx, 0, 2.6 * r, .czern(1)); p.kolo(gx - 0.9 * r, -r, 0.75 * r, .biel(1))
                            }
                        }
                    }
                    p.c.addPath(Pedzel.zaokr(-sz / 2, -Self.gh / 2, sz, Self.gh, 14)); p.c.clip(); p.a *= ogr(1 - 3 * ro)
                    p.napis(tr("Ustawienia"), ix + 19, 0)
                }
            }
        }
        if pod.x > 0.01 { p.z { p.a *= ogr(pod.x); p.napis(podT, 0, 67 + 3 * (1 - pod.x), st: 12.5, .biel(0.86), .srodek) } }
    }

    // ---------- agenci, minutniki i mini aplikacje pod skrzydłami ----------

    private func rysujRzedy(_ p: Pedzel) {
        var n = 0
        for (i, a) in agenci.enumerated() {
            let w = wchodzi(F(n)) * ogr(a.a.x), y = a.wy.x + Tempo.skok * (1 - wchodzi(F(n))), k = a.n.x
            n += 1
            if w < 0.01 { continue }
            p.z {
                p.a *= w
                if k > 0.01 { p.plyta(-251, y - 14, 502, 44, 13, .biel(0.10 * k)) }
                p.napis(Napisy.skroc(a.nazwa.isEmpty ? tr("Agent {nr}", ["nr": a.nr]) : a.nazwa, do: 400, Zlozony.pismo(15.5, .medium)), -218, y, st: 15.5, .biel(miedzy(1, 0.66, ogr(a.pt.x))))
                p.podmiana(a.krok, -218, y + 18, st: 13, waga: .regular, do: a.etapow > 0 ? 360 : 420, .biel(0.66))
                p.z { p.a *= 1 - ogr(k); for j in 0..<a.etapow { p.kolo(236 - 9 * F(a.etapow - 1 - j), y + 8, j == a.etap ? 2.6 : 2.2, j <= a.etap ? .krem : .biel(0.24)) } }
                p.iksik(230, y + 8, k, wcis && trzymana == .agentX(i) ? 1 : 0)
                p.ptaszek(-236, y, a.pt.x)
            }
        }
        for (i, m) in zywe.enumerated() {
            let w = wchodzi(F(n + i)), y = m.wy.x + Tempo.skok * (1 - w), k = m.un.x, q = m.wiersz, sz = min(300, szer(q.glowne, 17))
            if w < 0.01 { continue }
            p.z {
                p.a *= w
                if k > 0.01 { p.plyta(-251, y - 14, 502, 44, 13, .biel(0.10 * k)) }
                p.napis(Napisy.skroc(q.glowne, do: 300, Zlozony.pismo(17, .medium)), -218, y + 8, st: 17, cyfry: true)
                p.napis(Napisy.skroc(q.obok, do: 420 - sz, Zlozony.pismo(15, .medium)), -218 + sz + 14, y + 8, .biel(0.66))
                p.iksik(230, y + 8, k, wcis && trzymana == .zywyX(i) ? 1 : 0)
            }
        }
    }

    // ---------- panel ----------

    private func rysujPanel(_ p: Pedzel) {
        for (i, r) in suwaki.enumerated() {
            let u = wchodzi(F(i)), y = Self.rzad(i) + Tempo.skok * (1 - u)
            if u > 0.01 { p.z { p.a *= u; p.napis(r.nazwa, -243, y, st: 14.5); p.suwak(r, y, Self.tor) } }
        }
        let u = wchodzi(F(suwaki.count))
        for (i, r) in przelaczniki.enumerated() where u > 0.01 {
            let sz = Self.przelW(i)
            p.z {
                p.a *= u; p.przesun(Self.przelX(i) + sz / 2, Self.przelY + Tempo.skok * (1 - u)); p.skaluj(1 - 0.03 * r.w.x)
                p.plyta(-sz / 2, -19, sz, 38, 19, .biel(0.13 + 0.05 * r.n.x + 0.04 * r.w.x))
                rysujOkoZNazwa(p, r, -sz / 2 + 19)
            }
        }
        // Języki to jeden wybór, a nie trzy przełączniki: leżą na wspólnej płytce, a otwarte jest na niej jedno oko.
        let v = wchodzi(F(suwaki.count + 1))
        if v > 0.01 {
            p.z {
                p.a *= v; p.przesun(0, Self.jezykY + Tempo.skok * (1 - v))
                p.plyta(-243, -19, 486, 38, 19, .biel(0.13))
                for (i, r) in jezyki.enumerated() {
                    p.z {
                        p.przesun(Self.jezykX(i) + Self.jezykW / 2, 0); p.skaluj(1 - 0.03 * r.w.x)
                        p.plyta(-Self.jezykW / 2 + 3, -16, Self.jezykW - 6, 32, 16, .biel(0.09 * (1 - ogr(r.p.x)) + 0.05 * r.n.x + 0.04 * r.w.x))
                        rysujOkoZNazwa(p, r, 9 - (25 + szer(r.nazwa, 14)) / 2)
                    }
                }
            }
        }
        // Nazwy stoją w linii z suwakami, a gdy któraś pora jest dłuższa („codziennie 8:00”), wszystkie razem ustępują jej miejsca.
        let nazwy = max(Self.tor.minX, -206 + (plany.map { min(150, szer($0.kiedy, 14.5, .medium)) }.max() ?? 0))
        for (i, q) in plany.enumerated() {
            let u = wchodzi(F(suwaki.count + 2 + i)), a = u * ogr(q.a.x), y = q.y.x + Tempo.skok * (1 - u), n = q.n.x
            if a <= 0.01 { continue }
            p.z {
                p.a *= a
                if n > 0.01 { p.plyta(-251, y - Self.planH / 2 + 1, 502, Self.planH - 2, 12, .biel(0.10 * n)) }
                p.swiatlo(-236, y, q.nie ? 0 : q.j.x, 0.86)
                p.napis(Napisy.skroc(q.kiedy, do: 150, Zlozony.pismo(14.5, .medium)), -220, y, st: 14.5, .biel(0.62))
                p.napis(Napisy.skroc(q.co, do: 212 - nazwy, Zlozony.pismo(15, .medium)), nazwy, y)
                p.iksik(230, y, n, wcis && trzymana == .planX(i) ? 1 : 0)
            }
        }
    }

    private func rysujOkoZNazwa(_ p: Pedzel, _ r: Przel, _ x: F) {
        p.z { p.przesun(x, 0); p.skaluj(1.35); Oczy(wzrok: CGPoint(x: wx.x * 0.6, y: wy.x * 0.6)).oko(w: p.c, strona: -1, powieka: ogr(r.p.x)) }
        p.napis(r.nazwa, x + 16, 0, st: 14, .biel(miedzy(0.95, 0.60, ogr(r.p.x))))
    }

    // ---------- słowa ----------

    // Ile światła pada na punkt: słowa jaśnieją tam, gdzie wisi świetlik.
    private func pada(_ x: F, _ y: F) -> F {
        ogr(sw.reduce(0) { s, q in let a = x - q.x.x, b = y - q.y.x; return s + ogr(q.j.x) * exp(-(a * a / 2600 + b * b / 1500)) })
    }

    // k: od wypowiedzianego zdania (0) do cytatu nad pracą (1). To wciąż te same słowa, tylko mniejsze i cichsze.
    private func rysujSlowa(_ p: Pedzel, _ k: F = 0) {
        let zywo = ogr(jasnoSlow.x)
        p.z {
            p.przesun(Self.L, 47); p.skaluj(miedzy(1, 13.0 / 15, k))
            let u0 = wejscie(T - zdanieOd, 0.20) * ogr(1 - pierwszy.x * 1.4)
            if u0 > 0.01 { p.napis(String(Jezyk.cudzyslow.otwiera), -Slowo.kreska, -20 * pierwszy.x + 4 * (1 - u0), waga: .regular, .biel(miedzy(miedzy(0.50, 0.62, k), 1, zywo) * u0)) }
            rysujKazde { s, u, dy in
                // Wiersz, który odjeżdża, gaśnie u góry, a następny zapala się dopiero, gdy wjedzie na swoje miejsce: pod nim może już stać krok albo sam brzeg wyspy.
                let ktory = F(s.rzad) - pierwszy.x, y = 20 * ktory, widac = ogr(1 + ktory * 1.4) * ogr(1 - (ktory - 1) * 1.8) * u
                guard widac > 0.01 else { return }
                let j = zywo > 0.99 ? 0 : pada(Self.L + s.x.x + s.szeroko / 2, 47 + y) * (1 - k), cicho = miedzy(0.50 + 0.50 * j, 0.62, k)
                p.z {
                    p.a *= widac
                    p.napis(s.napis.t + " ", s.x.x, y + dy, waga: .regular, Barwa(r: 1, g: 1 - 0.047 * j * (1 - zywo), b: 1 - 0.18 * j * (1 - zywo), a: miedzy(cicho, 1, zywo)))
                }
            }
        }
    }
    private func rysujKazde(_ slowo: (Slowo, F, F) -> Void) {
        for s in ginace { slowo(s, s.a * max(0, 1 - (T - s.od) / Slowo.gasnie), 0) }
        for s in slowa { let u = wejscie(T - s.od, 0.20); slowo(s, u, 4 * (1 - u)) }
    }
    private func rysujCytat(_ p: Pedzel) {
        guard !cytat.isEmpty else { return }
        if wierszeMowy.count == 1 { let u = cytatStoi ? 1 : wchodzi(); p.z { p.a *= u; rysujSlowa(p, cytatStoi ? ogr(cyt.x) : 1) }; return }
        let u = wchodzi()
        p.z { p.a *= u; let q = Jezyk.cudzyslow, otw = String(q.otwiera); p.napis(otw + cytat + String(q.zamyka), Self.L - szer(otw, 13, .regular), 47 + Tempo.skok * (1 - u), st: 13, waga: .regular, .biel(0.62)) }
    }

    // ---------- praca ----------

    // To, co Sowa zrobiła, zanim zdanie się skończyło.
    private func rysujRobione(_ p: Pedzel) {
        let u = ogr(aRobione.x)
        if u > 0.01 { p.z { p.a *= u; p.podmiana(robione, Self.L + 20, yRobione.x + Tempo.skok * (1 - u), st: 16, do: 380) } }
    }

    private func rysujKroki(_ p: Pedzel) {
        let L = Self.L, kol: F = 380
        for (i, r) in rz.enumerated() {
            let w = krokStoi && !maPlan ? ogr(aRobione.x) : wchodzi(maPlan ? 2.2 + F(i) * 1.4 : 2.2), a = ogr(r.a.x) * w // światło siada pierwsze, a krok wychodzi spod niego
            if a < 0.01 { continue }
            let j = maPlan ? r.j.x : 1, u = ogr((j - 0.5) * 2), y = yRzedu(i) + Tempo.skok * (1 - w)
            p.z { p.a *= a; p.przesun(L + 20, y); p.skaluj(miedzy(0.95, 1, u)); p.podmiana(r.t, 0, 0, st: 16, do: kol, .biel(miedzy(0.55, 1, u))) }
            if r.pa.x > 0.5, !r.pod.t.isEmpty { p.z { p.a *= a * gladko(r.pa.x * 2 - 1); p.podmiana(r.pod, L + 20, y + 19 - 4 * (1 - r.pa.x), st: 13, waga: .regular, do: kol, .biel(0.66)) } }
            if r.pt.x > 0.02 { p.z { p.a *= a * miedzy(1, 0.72, ogr((r.pt.x - 0.8) * 5)); p.ptaszek(L + 5, y, r.pt.x) } }
        }
    }

    // ---------- odpowiedź ----------

    private func rysujOdpowiedz(_ p: Pedzel, _ u: Uklad) {
        let t = od - zwloka
        if !u.tytul.isEmpty { // światło przy tytule mówi: przy tym warto się zatrzymać
            let w = wejscie(t)
            p.z {
                p.a *= w; p.swiatlo(u.L + 5, 50, 0.55 + 0.35 * blysk(t - 0.25), 1.05)
                p.napis(Napisy.skroc(u.tytul, do: u.W - 44 - 90, Zlozony.pismo(17, .semibold)), u.L + 20, 50 + Tempo.skok * (1 - w), st: 17, waga: .semibold)
            }
        }
        let pierwszy: F = u.tytul.isEmpty ? 0 : 1
        if u.nadmiar > 0 {
            p.z {
                p.c.clip(to: CGRect(x: -u.W / 2, y: u.gora - 14, width: u.W, height: u.okno + 30))
                u.rysuj(p, u.L, u.gora - przewin.x, od: t - Tempo.rzad * pierwszy, swieci: swieciOd - Tempo.rzad * pierwszy, okno: (u.gora - 6, u.gora + u.okno + 8))
                let dl = u.okno * u.okno / u.wysokosc // ile tekstu widać z całości
                p.plyta(u.W / 2 - 10, u.gora - 4 + (u.okno - dl) * przewin.x / u.nadmiar, 3, dl, 1.5, .biel(0.28 * wejscie(t)))
            }
        } else { u.rysuj(p, u.L, u.gora, od: t - Tempo.rzad * pierwszy, swieci: swieciOd - Tempo.rzad * pierwszy, zegary: zegary) }
    }

    // ---------- pytanie ----------

    private func rysujPytanie(_ p: Pedzel) {
        guard let pyt else { return }
        let L = Self.L
        pyt.rysuj(p, L, 50, od: od - zwloka)
        if !dymek.isEmpty, !dymekLeci { let u = wchodzi(2); p.z { p.a *= u; rysujDymek(p, L + szerDymka / 2, pytDymekY + 7 + wysDymka / 2 + Tempo.skok * (1 - u), miedzy(0.96, 1, u), 0) } }
        if !podpis.isEmpty { let u = wchodzi(3); p.z { p.a *= u; p.napis(podpis, L, pytGuzY - 16 + Tempo.skok * (1 - u), st: 13, Barwa(r: 1, g: 0.81, b: 0.49)) } }
        let u = wchodzi(4), n = guzNie, t = guzTak, o = Tempo.skok * (1 - u)
        p.z {
            p.a *= u
            p.pigulka(n.minX, n.minY + o, n.width, 36, tr("Nie"), nNie.x, wcNie.x); p.pigulka(t.minX, t.minY + o, t.width, 36, tr("Tak"), nTak.x, wcTak.x, jasna: 1)
        }
    }
    // Wiadomość, o którą Sowa pyta, wygląda jak wiadomość. Po „Tak” odlatuje tam, dokąd lecą wysłane.
    private var szerDymka: F { (dymek.map { szer($0, 15, .regular) }.max() ?? 0) + 30 }
    private var wysDymka: F { F(dymek.count) * 20 + 14 }
    private func rysujDymek(_ p: Pedzel, _ x: F, _ y: F, _ k: F, _ kat: F) {
        let w = szerDymka, h = wysDymka
        p.z {
            p.przesun(x, y); p.c.rotate(by: kat); p.skaluj(k)
            let ksztalt = CGMutablePath(); ksztalt.addRoundedRect(in: CGRect(x: -w / 2, y: -h / 2, width: w, height: h), cornerWidth: min(18, h / 2), cornerHeight: min(18, h / 2))
            let ogon = CGMutablePath(), q = h / 2 - 27
            ogon.move(to: CGPoint(x: w / 2 - 1, y: 8 + q)); ogon.addQuadCurve(to: CGPoint(x: w / 2 + 6, y: 27.4 + q), control: CGPoint(x: w / 2 - 1, y: 22 + q))
            ogon.addQuadCurve(to: CGPoint(x: w / 2 - 15, y: 23 + q), control: CGPoint(x: w / 2 - 7, y: 29 + q)); ogon.addLine(to: CGPoint(x: w / 2 - 18, y: 8 + q)); ogon.closeSubpath()
            p.wypelnij(ksztalt.union(ogon), .biel(0.15))
            for (i, t) in dymek.enumerated() { p.napis(t, -w / 2 + 15, -h / 2 + 17 + 20 * F(i), waga: .regular) }
        }
    }
    private func rysujLot(_ p: Pedzel) {
        guard dymekLeci, zgoda == 1 else { return } // dolatuje także wtedy, gdy Sowa w tej samej chwili zaczyna co innego
        let u = ogr(zgodaOd / Self.lotDymka), e = u * u, w = szerDymka
        if u < 1 { p.z { p.a *= 1 - e * e; rysujDymek(p, miedzy(Self.L + w / 2, Self.R + 60, e), miedzy(pytDymekY + 7 + wysDymka / 2, 20, Foundation.pow(u, 1.4)), miedzy(1, 0.12, e), -0.10 * e) } }
    }
    private func rysujDecyzje(_ p: Pedzel) {
        if zgoda == 0 { let u = wchodzi(); p.z { p.a *= u; p.napis(tr("Dobrze, zostawiam."), Self.L, 50 + Tempo.skok * (1 - u), st: 16) } }
    }

    // ---------- stopka ----------

    // Widget zostaje na swoim miejscu, a to, co Sowa słyszy, robi i krótko odpowiada, mieści się w jednym wierszu pod nim.
    func rysujStopke(_ p: Pedzel) {
        guard let stopka else { return }
        let x = lewy, u = wchodziWStopce(), y = yStopki + Tempo.skok * (1 - u), kol = szerTresci - 44 - 20 - 34
        p.z {
            p.a *= u
            switch stopka {
            case .slychac, .mysli:
                let zywo = ogr(jasnoSlow.x)
                p.z {
                    p.c.clip(to: CGRect(x: x + 18, y: y - 14, width: kol + 4, height: 28))
                    rysujKazde { s, u, dy in
                        let xs = x + 20 - tasma.x + s.xt.x
                        guard u > 0.01, xs < x + kol + 22, xs + s.szeroko > x + 16 else { return }
                        let ile = Pedzel.zapis?.napisy.count ?? 0
                        p.z { p.a *= u; p.napis(s.napis.czyste + " ", xs, y + dy, waga: .regular, .biel(miedzy(0.62, 1, zywo))) }
                        Pedzel.zapis?.przytnij(CGRect(x: x + 18, y: y - 14, width: kol + 4, height: 28).applying(p.c.ctm), od: ile, mgla: tasma.x > 0.5 ? 26 : 0, mglaTasmy.x)
                    }
                    if tasma.x > 0.5 { p.mgla(CGPoint(x: x + 20 + min(26, tasma.x), y: 0), CGPoint(x: x + 19, y: 0)) } // początek długiego zdania ucieka pod światło
                    if mglaTasmy.x > 0.5 { p.mgla(CGPoint(x: x + kol + 22 - mglaTasmy.x, y: 0), CGPoint(x: x + kol + 22, y: 0)) } // a nowe słowa wyłaniają się z drugiej strony, dopóki taśma jedzie
                }
                if zywo > 0.02 { // koniec zdania: słupki głosu zbierają się w światło, które zapala się w tym samym miejscu
                    p.z { p.a *= ogr(zywo * 1.8); p.paski(x - 1, y, max(0.12, poziom), k: 0.62, zbior: gladko(1 - zywo), w: sw.first.map { CGPoint(x: $0.x.x, y: $0.y.x) } ?? CGPoint(x: x + 5, y: y)) }
                }
            case .robi, .plan: p.podmiana(robiTeraz, x + 20, y, st: 15, do: kol, .biel(0.92))
            case .odp: odp?.rysuj(p, x, y - wierszyStopki.x * 21, od: odStopki - zwlokaStopki, swieci: swieciOd, zegary: zegary)
            case .przerwane: p.napis(tr("Przerwane"), x, y)
            default: break
            }
        }
    }

    // ---------- światła ----------

    private func rysujSwiatla(_ p: Pedzel) {
        let kroki = faza == .plan || faza == .robi, wPlanie = stopka == nil && kroki
        for (i, s) in sw.enumerated() {
            if wPlanie, rz.indices.contains(i), rz[i].pt.cel > 0, rz[i].pt.x > 0 { // świetlik sam rysuje ptaszka, gdy już usiądzie
                let q = Pedzel.czubek(ogr(rz[i].pt.x)); s.rysuj(p, CGPoint(x: Self.L + 5 + q.x, y: yRzedu(i) + q.y), mnoz: ogr(rz[i].a.x))
            } else { s.rysuj(p) }
        }
    }

    // ---------- cofanie ----------

    // Światło obchodzi przycisk i zjada jego brzeg. Dopóki brzeg świeci, da się wrócić.
    private static func obwod(_ x: F, _ y: F, _ w: F, _ h: F, _ u: F) -> CGPoint {
        let r = h / 2, a = w - 2 * r, D = 2 * a + 2 * .pi * r
        var s = ogr(u) * D
        if s < a / 2 { return CGPoint(x: x + w / 2 + s, y: y) }
        s -= a / 2; if s < .pi * r { return CGPoint(x: x + w - r + r * sin(s / r), y: y + r - r * cos(s / r)) }
        s -= .pi * r; if s < a { return CGPoint(x: x + w - r - s, y: y + h) }
        s -= a; if s < .pi * r { return CGPoint(x: x + r - r * sin(s / r), y: y + r + r * cos(s / r)) }
        return CGPoint(x: x + r + s - .pi * r, y: y)
    }

    func rysujCofke(_ p: Pedzel) {
        guard let q = cofki.first else { return }
        let R = cofkaR, L = -R, w = q.w, x = R - w, yo = cofkaY, y = yo - 17, a = ogr(q.a.x), b = ogr(q.gz.x)
        // Wiersz jedzie na krawędzi i sam odsłania to, co wchodzi nad niego: praca nie świeci przez jego słowa.
        if a > 0.01 { p.zaslon(od: goraCofki - 9, do_: goraCofki, a) }
        let wchlania = q.pamiec && q.etap == .mija, t = q.po // słowa wciąga światło, a światło wpada Sowie w oko
        if q.etap == .cofa, q.po > 0.40 { p.z { p.a *= a; p.napis(q.potem.isEmpty ? (q.pamiec ? tr("Nie zapamiętuję.") : tr("Cofnięte.")) : q.potem, L, yo, st: 15) } }
        else {
            let ile = q.pamiec ? Cofka.przed.count : 0, kolumna = R - L - w
            for (n, wiersz) in q.wiersze.enumerated() {
                let caly = Zlozony.z(wiersz, 15), yw = yo + 20 * (F(n) - F(q.wiersze.count - 1) / 2)
                if !wchlania { p.z { p.a *= a; p.znaki(caly, L, yw, 15) { X in n == 0 && ile > 0 && X - L < szer(Cofka.przed, 15) ? .biel(0.62) : .biel(1) } }; continue }
                p.odnotuj(caly, L, yw, 15, 1 - ogr((t - 0.34) / 0.9))
                for (i, z) in caly.znaki.enumerated() {
                    let u = gladko((ogr((t - 0.34) / 0.72) - (z.x + F(n) * 60) / (kolumna + 60) * 0.52) / 0.44)
                    if u >= 1 { continue }
                    let X = miedzy(L + z.x, L - 2, u * u), Y = miedzy(yw, yo, u * u) - sin(u * .pi) * 5, al = 1 - u * u * u
                    if al < 0.01 { continue }
                    p.z {
                        p.a *= al; p.przesun(X, Y); p.skaluj(miedzy(1, 0.25, u)); p.farba(n == 0 && i < ile ? .biel(0.62) : .biel(1))
                        p.c.textMatrix = CGAffineTransform(scaleX: 1, y: -1)
                        var g = z.g, o = CGPoint(x: 0, y: -15 * 0.355); CTFontDrawGlyphs(z.f, &g, &o, 1, p.c)
                    }
                }
            }
        }
        if b > 0.01 {
            p.z {
                p.a *= b; p.pigulka(x, y, w, 34, q.guzik, q.n.x, q.wc.x)
                let u = ogr(q.u.x), sk = 1 - 0.045 * q.wc.x
                guard u < 0.995 else { return }
                p.przesun(x + w / 2, y + 17); p.skaluj(sk); p.przesun(-x - w / 2, -y - 17); p.kreska(Barwa(r: 1, g: 0.87, b: 0.63, a: 0.85), 1.8)
                for i in 0...80 { let v = Self.obwod(x, y, w, 34, miedzy(u, 1, F(i) / 80)); if i == 0 { p.c.move(to: v) } else { p.c.addLine(to: v) } }
                p.c.strokePath()
            }
        }
        var s = Self.obwod(x, y, w, 34, ogr(q.u.x)), r: F = 1, j = ogr(q.lj.x)
        if wchlania {
            // Gaśnie na przycisku i zapala się przy słowach: lot w poprzek przekreśliłby odpowiedź, która stoi wyżej.
            let lot = gladko((t - 1.34) / 0.52), lx = L - 5
            if lot <= 0 { if t < 0.13 { j *= 1 - t / 0.13 } else { s = CGPoint(x: lx, y: yo); j *= gladko((t - 0.13) / 0.16); r = 1 + 0.55 * sin(ogr((t - 0.34) / 0.9) * .pi / 2) } }
            else { let e = (1 - lot) * (1 - lot), m = 2 * (1 - lot) * lot, k = lot * lot; s = CGPoint(x: e * lx + m * (lx - 6) + k * ox.x, y: e * yo + m * (yo - 40) + k * oy.x); r = miedzy(1.55, 0.55, lot) }
            if q.polknela { j = 0 }
        }
        p.swiatlo(s.x, s.y, j, r)
    }

    // ---------- praca agentów z bliska ----------

    // Oczy lecą nad mgłą krawędzi: słowa już zgasły, a one jeszcze wracają do ucha, każde w swoje światło.
    private func rysujOczyAgentow(_ p: Pedzel) {
        guard let podglad else { return }
        let teraz = Double(T), spokojnie = Spr.spokojnie
        for (i, r) in podglad.rzedy.enumerated() {
            let u = podglad.wyszlo(i, teraz, spokojnie: spokojnie), j = ogr(r.a.x), ucho = uchoAgenta(r.oko.numer)
            guard u > 0.002, j > 0.002 else { continue }
            p.z {
                p.a *= min(1, 2 * j) * gladko(u / 0.34)
                if Pedzel.zapis != nil { let q = r.oko.pole(ucho: ucho, na: r.pole, u: u, teraz: teraz, spokojnie: spokojnie); p.znak("oko agenta \(r.oko.numer)", q.minX, q.minY, q.width, q.height) }
                r.oko.narysuj(w: p.c, ucho: ucho, na: r.pole, u: u, zmruzone: max(podglad.zmruzone(teraz), 1 - gladko(1.4 * j)), teraz: teraz, spokojnie: spokojnie) // odchodzi z zamkniętym okiem
            }
        }
    }

    private func rysujPodglad(_ p: Pedzel) {
        guard let podglad, aPod.x > 0.01 else { return }
        let teraz = Double(T), a = ogr(aPod.x), W = Self.pracaW, L = Self.L, sam = ogr(podglad.sam.x)
        for (i, r) in podglad.rzedy.enumerated() {
            let oko = r.oko, pole = r.pole, j = ogr(r.a.x), kol = W - 44 - pole.width - 18
            p.z {
                p.a *= a * j
                func linie(_ t: [String], _ a: F, _ dy: F) { if a > 0.01 { p.z { p.a *= a; for (n, t) in t.enumerated() { p.napis(t, L, pole.minY + 28 + 19 * F(n) + dy, st: 16) } } } }
                p.podmiana(r.nazwa, L, pole.minY + 9, st: 13, waga: .regular, do: kol, .biel(0.66))
                linie(r.dawne, r.co.stary, -5 * (1 - r.co.stary)); linie(r.linie, r.co.nowy, 5 * (1 - r.co.nowy))
                guard sam > 0.01 else { return }
                p.a *= sam
                // Kroki kończą się nad etapami i nie są ucinane w połowie liter: ostatni gaśnie, zanim tam dojdzie.
                let y0 = pole.minY + 49 + r.nizej.x, dolListy = pole.minY + (oko.etapy.isEmpty ? 92 : 78)
                for q in oko.wiersze(teraz, pomin: oko.maPlan ? 0 : 1, spokojnie: Spr.spokojnie) {
                    let jasnosc = q.jasnosc * gladko((dolListy - y0 - q.y) / 7) * gladko((q.y + 9) / 9)
                    if jasnosc > 0.01 { p.napis(Napisy.skroc(q.tekst, do: kol, Napisy.pismo(13)), L, y0 + q.y, st: 13, waga: .regular, .biel(jasnosc)) }
                }
                // Etapy agenta: to samo co plan Sowy zwinięty w uchu.
                for n in oko.etapy.indices {
                    let x = L + 4 + 13 * F(n), y = pole.minY + 87
                    if n < oko.etap { p.kolo(x, y, 1.8, Barwa(r: 1, g: 0.976, b: 0.91, a: 0.7)) } else { p.swiatlo(x, y, n == oko.etap ? 0.85 : 0.22, 0.75) }
                }
            }
        }
    }
}

extension Uklad {
    // od: ile czasu tekst jest na ekranie. Wiersze dochodzą jeden po drugim, a potem po zaznaczonych słowach przechodzi światło i zostaje w nich barwa.
    // swieze: słowa, które właśnie się podmieniły (liczba pod palcem na suwaku); wie o nich tylko sprawdzian ruchu.
    // swieci: ile świeci już wyróżnienie, gdy tekst zmienił miejsce: wchodzi wtedy od nowa, ale zapalone słowa zostają zapalone.
    // zegary: ile stoją wiersze dopisane w trakcie czytania. Każdy ma swój, więc słowa, które ktoś już czyta, ani drgną.
    func rysuj(_ p: Pedzel, _ x: F, _ y0: F, od: F = 9, swieci: F? = nil, okno: (F, F)? = nil, barwa: Barwa = .biel(0.96), swieze: [Slowko] = [], zegary: [F] = []) {
        let zapis = Pedzel.zapis, slowka = zapis == nil ? [] : slowka
        for (i, w) in wiersze.enumerated() { for (n, w) in Self.partie(w).enumerated() {
            let partia = w.first!.partia, kolej = Tempo.rzad * F(i), dopisane = partia == 0 ? nil : zegary.indices.contains(partia - 1) ? zegary[partia - 1] : 9
            let u = wejscie(min(od - kolej, dopisane ?? 9)), t = dopisane ?? (swieci ?? od) - kolej, Y = y0 + y[i] + Tempo.skok * (1 - u)
            var a = u
            if let okno { a *= ogr((Y - okno.0 + 6) / 12) * ogr((okno.1 - Y + 6) / 12) }
            if a < 0.01 { continue }
            let X = x + (punkty[i] ? 16 : 0)
            p.z {
                p.a *= a
                if n == 0, maKropke(i) { p.kolo(x + 5, Y + 0.5, 2.2, Barwa(r: 1, g: 0.86, b: 0.60, a: 0.95)) }
                // Sprawdzian widzi każde słowo osobno, więc wie, które stało, a które się zmieniło.
                for q in slowka where q.wiersz == i && q.partia == partia { p.odnotuj(Zlozony.z(q.t, st, Self.waga(q.mocny)), x + q.x, Y, st, barwa.a); if swieze.contains(q) { zapis?.swieza() } }
                Pedzel.zapis = nil; defer { Pedzel.zapis = zapis }
                for k in w {
                    guard k.mocny else { p.napis(k.t, X + k.x, Y, st: st, waga: Self.waga(false), barwa); continue }
                    let z = Zlozony.z(k.t, st, Self.waga(true)), idzie = Spr.spokojnie ? 1 : ogr((t - 0.20) / (0.26 + 0.0009 * z.szer)), czolo = X + k.x - 20 + (z.szer + 44) * idzie
                    if idzie > 0, idzie < 1 { p.z { p.c.translateBy(x: czolo - 6, y: Y); p.c.scaleBy(x: 1.5, y: 1); p.poswiata(0, 0, 17, Poswiata.bursztyn, 0.55 * sin(idzie * .pi)) } }
                    p.znaki(z, X + k.x, Y, st) { x in let u = gladko((czolo - x) / 24); return Barwa(r: 1, g: miedzy(1, 0.86, u), b: miedzy(1, 0.60, u), a: barwa.a / 0.96) }
                }
            }
        } }
    }
    // Wiersz, do którego coś dopisano, ma dwie części: tę, która stoi, i tę, która wchodzi.
    private static func partie(_ w: [Kawalek]) -> [ArraySlice<Kawalek>] {
        guard let a = w.first, let b = w.last, a.partia != b.partia else { return w.isEmpty ? [] : [w[...]] }
        return w.indices.reduce(into: []) { cz, i in if let o = cz.last, o.first!.partia == w[i].partia { cz[cz.count - 1] = w[o.startIndex...i] } else { cz.append(w[i...i]) } }
    }
    private func maKropke(_ i: Int) -> Bool { punkty[i] && (i == 0 || !punkty[i - 1] || y[i] - y[i - 1] > st + 7.5) }
    func kropki(_ p: Pedzel, _ x: F, _ y0: F) { for i in wiersze.indices where maKropke(i) { p.kolo(x + 5, y0 + y[i] + 0.5, 2.2, Barwa(r: 1, g: 0.86, b: 0.60, a: 0.95)) } }
}

extension Pedzel {
    // Suwak jest wydłużonym okiem Sowy: jasne białko pokazuje, ile jest nastawione, a gałka to źrenica.
    func suwak(_ r: Suwak, _ y: F, _ tor: CGRect) {
        let p = self, g = r.guma.x, h = tor.height - abs(g) * 0.30, x0 = tor.minX + min(0, g), w = tor.width + abs(g), v = r.v.x, rz = r.roz.x
        func X(_ v: F) -> F { tor.minX + tor.height / 2 + v * (tor.width - tor.height) }
        p.z {
            let rynna = Pedzel.zaokr(x0, y - h / 2, w, h, h / 2)
            p.wypelnij(rynna, .biel(0.13 + 0.04 * rz)); p.c.addPath(rynna); p.c.clip()
            let px = X(v) + g * 0.8, kr = px + h / 2, wyp = Pedzel.zaokr(x0, y - h / 2, kr - x0, h, h / 2)
            let opis = r.opis(ogr(v)), so = szer(opis, 13.5), prawa = ogr(1 - 2 * r.strona.x), lewa = ogr(2 * r.strona.x - 1), gr = x0 + w - 14, xp = min(kr + 11, gr - so), xl = px - h / 2 - 7 - so
            func kropki(_ b: Barwa, _ od: F, _ ile: F) {
                guard let st = r.stopni else { return }
                for j in 0..<st { let q = X(F(j) / F(st - 1)); if ile > 0, q > od - 7, q < od + so + 7 { continue }; p.kolo(q, y, 1.8, b) }
            }
            kropki(.biel(0.34), xp, prawa)
            if prawa > 0 { p.z { p.a *= prawa; p.napis(opis, xp, y, st: 13.5, .biel(0.80)); Pedzel.zapis?.ruchoma() } }
            p.z {
                p.c.addPath(wyp); p.c.clip(); p.farba(.krem); p.c.fill(CGRect(x: x0, y: y - h, width: w, height: 2 * h)); kropki(.czern(0.22), xl, lewa)
                if lewa > 0 { p.a *= lewa; p.napis(opis, xl, y, st: 13.5, .czern(0.74)); Pedzel.zapis?.ruchoma() }
            }
            // Gałka jest źrenicą: rozszerza się pod palcem i patrzy tam, dokąd jedzie.
            let pz = (9.3 + 1.9 * rz) * (1 - 0.10 * min(1, abs(r.v.v) * 0.16)), vx = ogr(r.v.v * 1.1, -3, 3), sz = pz * (1 + abs(vx) * 0.035)
            p.farba(Barwa(r: 0.027, g: 0.027, b: 0.027)); p.c.fillEllipse(in: CGRect(x: px - sz, y: y - pz, width: 2 * sz, height: 2 * pz))
            p.kolo(px - 2.9 - vx * 0.8, y - 3.3, 2.2 + 0.35 * rz, .biel(1))
            if r.zegar >= 0 {
                p.kreska(Barwa(r: 0.94, g: 0.63, b: 0.19), 2.4)
                p.c.addArc(center: CGPoint(x: px, y: y), radius: 12.4, startAngle: -.pi / 2, endAngle: -.pi / 2 + 2 * .pi * ogr(r.zegar / (0.5 + 2.5 * r.v.cel)), clockwise: false); p.c.strokePath()
            }
        }
    }
}
