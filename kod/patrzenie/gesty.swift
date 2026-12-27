// Rozpoznawanie gestów z punktów dłoni. Bez kamery i bez Vision, żeby każdą regułę dało się sprawdzić testem.
// Współrzędne w pikselach kadru, y rośnie w górę, czas w sekundach. Odległości mierzymy w wielkościach dłoni,
// więc reguły są te same z pół metra i z dwóch.

import CoreGraphics

enum Gest: String, CaseIterable, Codable { case dlon, kciukGora, kciukDol, machniecie }

struct Dlon {
    var nadgarstek: CGPoint
    var palce: [[CGPoint]]                        // kciuk, wskazujący, środkowy, serdeczny, mały: po 4 punkty od nasady do czubka
    var pewne = [Bool](repeating: true, count: 5) // czubków rozmytych w ruchu Vision nie widzi i wtedy zgaduje
}

// prawie: gest zaczęty, ale za krótki. Nic nie znaczy, trafia do dziennika, żeby było z czego ustawić progi.
// dlugi: ta sama dłoń, zgłoszona już po pół sekundy, stoi dalej. Podniesioną w trakcie mówienia Sowa bierze za „stop” dopiero wtedy (sowa2.gest).
struct Znak: Equatable { var gest: Gest, czas: Double, prawie = false, dlugi = false, trwal = 0.0, zwroty = 0, wielkosc: CGFloat = 0 }

enum Progi {
    static let trzymaj = 0.5, prawieTrzymaj = 0.3, dlugo = 1.2
    static let luka = 0.25, opuszczona = 0.5       // zgubiona klatka to jeszcze nie opuszczona ręka
    static let bezruch: CGFloat = 0.35
    // Dwa zwroty, bo tak krótko macha się naprawdę: trzy łapały co trzecie takie machnięcie. Za to zwroty muszą iść w tempie machania,
    // a ręka wyraźnie bardziej w bok niż w górę. Bez tych dwóch warunków język migowy i gestykulacja dają fałszywe machnięcia.
    static let zwrot: CGFloat = 0.45, zwrotow = 2, okno = 2.0
    static let najszybciej = 0.1, najwolniej = 0.7, pion: CGFloat = 0.5
    static let przerwa = 0.45                      // w środku ruchu dłoń się rozmywa, ostre są tylko jej końce
    static let warta = 0.8                         // krócej widzianej ręki dziennik nie opisuje
}

func odl(_ a: CGPoint, _ b: CGPoint) -> CGFloat { hypot(a.x - b.x, a.y - b.y) }
func srednia(_ ps: [CGPoint]) -> CGPoint {
    let n = CGFloat(max(1, ps.count))
    return CGPoint(x: ps.reduce(0) { $0 + $1.x } / n, y: ps.reduce(0) { $0 + $1.y } / n)
}
// Kąt od pionu w górę, 0-180 stopni.
func odPionu(_ a: CGPoint, _ b: CGPoint) -> CGFloat { atan2(abs(b.x - a.x), b.y - a.y) * 180 / .pi }

extension Dlon {
    // Dłoń pochylona do kamery skraca się na długość, ale nie na szerokość.
    var rozmiar: CGFloat { max(odl(nadgarstek, palce[2][0]), 1.3 * odl(palce[1][0], palce[4][0])) }
    var srodek: CGPoint { srednia((1...4).map { palce[$0][0] }) }
    var czubki: CGPoint {
        let widoczne = (1...4).filter { pewne[$0] }
        return srednia((widoczne.isEmpty ? Array(1...4) : widoczne).map { palce[$0][3] })
    }

    func prosty(_ i: Int) -> Bool {
        let p = palce[i], droga = odl(p[0], p[1]) + odl(p[1], p[2]) + odl(p[2], p[3])
        return pewne[i] && odl(p[0], p[3]) > 0.88 * droga && odl(p[3], nadgarstek) > odl(p[1], nadgarstek)
    }
    func zgiety(_ i: Int) -> Bool { odl(palce[i][3], nadgarstek) < odl(palce[i][1], nadgarstek) }

    // Do machania wystarczą trzy palce: w ruchu jeden często się rozmywa.
    var machajaca: Bool { (1...4).filter(prosty).count >= 3 && odPionu(nadgarstek, srodek) < 60 }

    var ulozenie: Gest? {
        if (1...4).allSatisfy(prosty) { return odPionu(nadgarstek, srodek) < 45 ? .dlon : nil }
        guard pewne[0], (1...4).filter(zgiety).count >= 3, !(1...4).contains(where: prosty) else { return nil }
        let nasada = palce[0][1], czubek = palce[0][3], kat = odPionu(nasada, czubek)
        guard odl(nasada, czubek) > 0.4 * rozmiar else { return nil }
        let reszta = palce[1...4].flatMap { $0 }.map(\.y)
        if kat < 35, czubek.y > reszta.max()! { return .kciukGora }
        if kat > 145, czubek.y < reszta.min()! { return .kciukDol }
        return nil
    }
}

// Ręka, która była w kadrze i nie dała żadnego gestu. Same liczby: z nich widać, czego zabrakło. Rozmach i pion w wielkościach dłoni.
struct Reka: Equatable { var s: Double, klatek: Int, otwarta: Int, zwroty: Int, rozmach: CGFloat, pion: CGFloat }

// Jedna dłoń od pokazania do opuszczenia.
struct Slad {
    var srodek = CGPoint.zero, rozmiar: CGFloat = 1, widziany = 0.0
    private var poza: Gest?, od = 0.0, ostatnia = 0.0, kotwica = CGPoint.zero, zgloszona = false, dluga = false
    private var droga = [(t: Double, p: CGPoint)](), krancowa = 0.0, lewy: CGFloat = 0, prawy: CGFloat = 0
    private var odKiedy: Double?, klatek = 0, otwarta = 0, zwrotowRazem = 0, zakres = CGRect.null, cosZnaczyla = false
    private var kraniec: CGFloat?, strona: CGFloat = 0, zwroty = [Double](), najwiecej = 0, machnieta = false, machala = -Double.infinity

    mutating func klatka(_ t: Double, _ d: Dlon) -> [Znak] {
        (srodek, rozmiar, widziany) = (d.srodek, d.rozmiar, t)
        odKiedy = odKiedy ?? t; klatek += 1; otwarta += d.machajaca ? 1 : 0
        zakres = zakres.union(CGRect(origin: d.czubki, size: .zero))
        let znaki = machanie(t, d) + trzymanie(t, d)
        cosZnaczyla = cosZnaczyla || znaki.contains { !$0.prawie }
        return znaki
    }

    var reka: Reka? {
        guard !cosZnaczyla, let odKiedy, widziany - odKiedy >= Progi.warta else { return nil }
        return Reka(s: widziany - odKiedy, klatek: klatek, otwarta: otwarta, zwroty: zwrotowRazem, rozmach: zakres.width / rozmiar, pion: zakres.height / rozmiar)
    }

    // Ręka zniknęła albo zmieniła ułożenie.
    mutating func puszczona(_ t: Double) -> [Znak] { koniecPozy() + koniecMachania(t) }

    private mutating func trzymanie(_ t: Double, _ d: Dlon) -> [Znak] {
        var wynik = [Znak]()
        guard let u = d.ulozenie else {
            return poza != nil && t - ostatnia > (zgloszona ? Progi.opuszczona : Progi.luka) ? koniecPozy() : []
        }
        let punkt = u == .dlon ? d.czubki : d.palce[0][3]
        if u != poza || t - ostatnia > (zgloszona ? Progi.opuszczona : Progi.luka) {
            wynik += koniecPozy()
            (poza, od, kotwica, zgloszona, dluga) = (u, t, punkt, false, false)
        } else if !dluga, odl(punkt, kotwica) > Progi.bezruch * d.rozmiar {
            (od, kotwica) = (t, punkt)
        }
        ostatnia = t
        if !zgloszona, t - od >= Progi.trzymaj - 0.001 {
            zgloszona = true
            wynik.append(Znak(gest: u, czas: t, trwal: t - od, wielkosc: d.rozmiar))
        } else if u == .dlon, zgloszona, !dluga, t - od >= Progi.dlugo - 0.001 {
            dluga = true
            wynik.append(Znak(gest: u, czas: t, dlugi: true, trwal: t - od, wielkosc: d.rozmiar))
        }
        return wynik
    }

    private mutating func koniecPozy() -> [Znak] {
        defer { poza = nil; zgloszona = false; dluga = false }
        guard let poza, !zgloszona, ostatnia - od >= Progi.prawieTrzymaj else { return [] }
        return [Znak(gest: poza, czas: ostatnia, prawie: true, trwal: ostatnia - od, wielkosc: rozmiar)]
    }

    // Machanie to czubki palców, które zawracają w poziomie. Liczą się zwroty, a nie droga: jedno przesunięcie ręki
    // ma ich zero, odłożenie kubka jeden.
    private mutating func machanie(_ t: Double, _ d: Dlon) -> [Znak] {
        guard d.machajaca else { return t - machala > Progi.przerwa ? koniecMachania(t) : [] }
        machala = t
        let p = d.czubki, prog = Progi.zwrot * d.rozmiar
        droga.append((t, p))
        if let k = kraniec {
            // Zanim ruch się zacznie, liczą się oba krańce: ręka pojawia się zwykle w środku machania i od środka do końca ma za blisko.
            if strona == 0 {
                (lewy, prawy) = (min(lewy, p.x), max(prawy, p.x))
                if p.x - lewy > prog { strona = 1 } else if prawy - p.x > prog { strona = -1 }
                if strona != 0 { kraniec = p.x; krancowa = t }
            } else if (p.x - k) * strona > 0 { kraniec = p.x; krancowa = t }
            else if abs(p.x - k) > prog { strona = -strona; kraniec = p.x; zwroty.append(krancowa); zwrotowRazem += 1; krancowa = t }
        } else { kraniec = p.x; krancowa = t; (lewy, prawy) = (p.x, p.x) }
        zwroty.removeAll { t - $0 > Progi.okno }
        droga.removeAll { t - $0.t > Progi.okno }
        najwiecej = max(najwiecej, zwroty.count)
        if zwroty.isEmpty, najwiecej > 0 { return koniecMachania(t) }
        guard zwroty.count >= Progi.zwrotow, !machnieta, rowne(t), poziome else { return [] }
        machnieta = true
        (poza, zgloszona, dluga, ostatnia) = (.dlon, true, true, t) // dłoń zatrzymana po machaniu nie znaczy już „stop”
        return [Znak(gest: .machniecie, czas: t, zwroty: zwroty.count, wielkosc: d.rozmiar)]
    }

    private func rowne(_ t: Double) -> Bool {
        let ost = Array(zwroty.suffix(Progi.zwrotow))
        return zip(ost, ost.dropFirst()).allSatisfy { $1 - $0 >= Progi.najszybciej && $1 - $0 <= Progi.najwolniej }
    }
    private var poziome: Bool {
        let od = (zwroty.suffix(Progi.zwrotow).first ?? 0) - 0.3, ps = droga.filter { $0.t >= od }.map(\.p)
        let xs = ps.map(\.x), ys = ps.map(\.y)
        return (ys.max()! - ys.min()!) < Progi.pion * (xs.max()! - xs.min()!)
    }

    private mutating func koniecMachania(_ t: Double) -> [Znak] {
        defer { droga = []; kraniec = nil; strona = 0; zwroty = []; najwiecej = 0; machnieta = false }
        guard !machnieta, najwiecej == Progi.zwrotow - 1 else { return [] }
        return [Znak(gest: .machniecie, czas: t, prawie: true, zwroty: najwiecej, wielkosc: rozmiar)]
    }
}

// Vision oddaje dłonie w dowolnej kolejności. Bez śledzenia dwie nieruchome dłonie wyglądają jak jedna, która macha.
struct Sledzenie {
    private var slady = [Slad]()
    private(set) var odeszly = [Reka]()           // ręce, które w tej klatce zniknęły bez gestu

    mutating func klatka(_ t: Double, _ dlonie: [Dlon]) -> [Znak] {
        var wynik = [Znak]()
        odeszly = []
        slady = slady.filter { s in
            guard t - s.widziany > Progi.opuszczona else { return true }
            if let r = s.reka { odeszly.append(r) }
            var s = s; wynik += s.puszczona(t); return false
        }
        var pary = [(d: Int, s: Int, ile: CGFloat)]()
        for (i, d) in dlonie.enumerated() { for (j, s) in slady.enumerated() {
            let ile = odl(d.srodek, s.srodek) / max(d.rozmiar, s.rozmiar)
            if ile < 2 { pary.append((i, j, ile)) }
        } }
        var wolne = Set(dlonie.indices), zajete = Set<Int>()
        for p in pary.sorted(by: { $0.ile < $1.ile }) where wolne.contains(p.d) && !zajete.contains(p.s) {
            wolne.remove(p.d); zajete.insert(p.s)
            wynik += slady[p.s].klatka(t, dlonie[p.d])
        }
        for i in wolne.sorted() { var s = Slad(); wynik += s.klatka(t, dlonie[i]); slady.append(s) }
        return wynik
    }
}

// Pusty pokój ogląda pięć razy na sekundę, dłoń piętnaście.
struct Tempo {
    private var ostatnia = -Double.infinity, dlon = -Double.infinity

    mutating func bierz(_ t: Double) -> Bool {
        guard t - ostatnia >= (t - dlon < 2 ? 1.0 / 15 : 1.0 / 5) - 0.008 else { return false }
        ostatnia = t
        return true
    }
    mutating func bylaDlon(_ t: Double) { dlon = t }
}

// Sowa prosi o gesty po kolei. Stąd wiadomo, ile celowych przegapia, a wszystko poza ćwiczeniem jest przypadkiem.
struct Cwiczenie {
    static let naGest = 5.0, naRadosc = 1.2
    private(set) var wyniki = [(prosba: Gest, po: Double?, inne: [Gest])]()
    private let lista: [Gest]
    private var od: Double, udaneO: Double?, inne = [Gest]()

    init(_ lista: [Gest], od t: Double) { self.lista = lista; od = t }

    private var ktora: Int { wyniki.count - (udane ? 1 : 0) }
    var prosba: Gest? { ktora < lista.count ? lista[ktora] : nil }
    var udane: Bool { udaneO != nil }
    var koniec: Bool { prosba == nil }

    mutating func klatka(_ t: Double) {
        if let u = udaneO { if t - u >= Self.naRadosc { udaneO = nil; od = t } }
        else if let p = prosba, t - od >= Self.naGest { wyniki.append((p, nil, inne)); inne = []; od = t }
    }
    mutating func znak(_ g: Gest, _ t: Double) {
        guard let p = prosba, !udane else { return }
        if g == p { wyniki.append((p, t - od, inne)); inne = []; udaneO = t } else { inne.append(g) }
    }
}
