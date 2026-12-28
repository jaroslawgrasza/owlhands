// Sowa mieszka w notchu. Ten plik to jej pióro i lot oka po ekranie oraz wejście programu; sam notch jest w katalogu notch/:
// dziupla.swift (co się dzieje), obraz.swift (jak wygląda), ruch.swift (sprężyny i tempo), slowa.swift, klocki.swift (z czego składa się każdy widget),
// tablica.swift, widgety.swift, aplikacja.swift, agenci.swift, dzwieki.swift, okno.swift, jezyk.swift (napisy po angielsku i hiszpańsku)
// i przeglad.swift (sprawdzian ruchu, --przeglad).
//
// Sterowanie: jedna linia JSON na stdin, np. {"t":"dziala","tekst":"Klikam „Edit”","x":0.12}. Punkty liczą się od rogu głównego ekranu.
//
// Praca:
// slychac {tekst, robi} słowa na żywo, a "robi" to krok zrobiony, zanim zdanie się skończyło (puste albo brak: nic jeszcze), slyszy {tekst, dopisek} całe zdanie, cisza, slucha, poziom {v}, spoczynek
// plan {kroki, krok}, dziala {tekst, punkt, x} co robi teraz, a przy "mysli":true tylko się zastanawia
// odpowiedz {tekst, tytul, dlugie, dalej} całość naraz; **zaznaczone** świeci, "- " to punkt listy, tytul i dlugie każą jej czekać na iks.
//       "dalej":true to dopiero początek: całość przychodzi potem tą samą wiadomością i dopisuje się za słowami, które już stoją
// pyta {tekst, krotko, dymek, uwaga, x} zgoda; dymek to treść, która zaraz pójdzie w świat, a wtedy krotko zastępuje pytanie
// cofnij {nr, tekst, pamiec, przycisk, potem, ile} rzecz do cofnięcia; pamiec znaczy, że światło wpada Sowie w oko
// przerwane, koniec
//
// Widgety: {"t":"widget","nr":1,"rodzaj":...}
// minutnik {tytul, sekundy, gotowe, schowana} (schowana: od razu w uchu notcha), wykres {tytul, punkty:[{x,y}], jednostka, wybrany}, lista {tytul, pozycje:[{t,z}]},
// zdjecia {zdjecia:[{plik,opis}]}, plik {sciezka, tytul, czynnosci}, karta {tytul, wiersze:[{liczba,opis}|{nazwa,wartosc,udzial}|{tekst}], przyciski:[{napis}]}
// aplikacja {nazwa, tytul, kod, stan, adresy, szeroka, schowana} to program napisany przez Sowę; co umie, mówi notch/aplikacja.swift.
// Potem {"t":"aplikacja","nr":1,"dane":...,"pokaz":true,"zamknij":true} rozmawia z tą, która już żyje.
// tablica {tytul, wiersze:[WIERSZ], pisze} to widget pisany linijkami. Dalszy ciąg: {"t":"tablica","nr":1, ...}: dodaj [WIERSZ], wiersz {i,klocki}, ustaw {zmienna:wartość},
// gotowe; tytul razem z wiersze zmienia ją w miejscu. WIERSZ to 1-4 klocki: tekst, drobny, uwaga, punkt, kreska, liczba+opis, nazwa+wartosc+udzial, pozycja+z,
// przyciski [{napis, polecenie albo akcja}], suwak i licznik (nazwa zmiennej) +od,do,krok,wartosc,jednostka,nazwa, przelacznik+wartosc,nazwa, wybor+opcje,wartosc,nazwa,
// wykres i slupki [{x,y}]+jednostka, pierscien+opis, obraz+opis, zmienna+wartosc albo wzor. W każdym napisie {wzór} liczy się tutaj, a {wzór:1} mówi, ile miejsc po przecinku.
//
// Agenci: agenci {numery, mrugnal, opisy:[{numer,nazwa,krok,etapow,etap}]}, podglad {agenci:[{numer,nazwa,etapy,etap,kroki,ile,stan,obraz,tekst}]}
// Stan: mikrofon {wyciszony,nr}, kamera {patrzy,nr}, rozmowa {trwa,nr}, dziob {v}, dlon {x,y},
//       ustawienia {sluch,cierpliwosc,namysl,pytania (ostrożność: 0 to tryb auto),glos (0-1), uczy,wiesci,dzwieki,widzi, patrzy (czy przy włączonym widzeniu ekranu naprawdę teraz patrzy), jezyk (pl, en, es), plany:[{nr,kiedy,co,blisko}]}
//       zgoda {tak} padła głosem albo kciukiem, schowaj zdejmuje widget albo odpowiedź, panel otwiera ustawienia
//
// Pióro:
// {"t":"rysuj","znaki":[{"rodzaj":"obrys","x":100,"y":200,"w":80,"h":24,"kolor":"zielony","podpis":"Tutaj"}],"trwa":6}
// rodzaj: obrys, kolko, podkreslenie, zakreslacz, strzalka, skreslenie, numer biorą ramkę; ksztalt i trasa "punkty":[[x,y],...].
// strzalka z "skad":{x,y,w,h} biegnie od rzeczy do rzeczy. "gestosc" przy rysuj to siatka cyfr 0-9: gdzie na ekranie jest gęsto.
// {"t":"celuje","x":100,"y":200,"w":80,"h":24} wskazuje cel. Puste "celuje" wycofuje przewidywanie.
// {"t":"zmaz"} ściera ślad od początku. Zmazują też "przerwane" i "slyszy" (bez "zostaw").
//
// W drugą stronę, na stdout, idzie to, co kliknął użytkownik: mikrofon {wyciszony,nr}, kamera {patrzy,nr}, rozmowa {trwa,nr}, stop,
// schowaj {co,nr} (widget albo odpowiedz zeszły z wierzchu, a minutnik już nie odlicza: ten sam iks na otwartym minutniku tylko odsyła go do ucha),
// zgoda {tak}, cofnij {nr}, zapamietane {nr}, przepadlo {nr}, ustaw {co,v}, plan_usun {nr}, agent_stop {nr}, agent_pokaz {nr},
// widget {nr,i,napis,z,polecenie}, minutnik {nr,tytul,pod} (pod: numer widgetu, który został na wierzchu), minutnik_zostalo {nr,sekundy} po „+1 min”, tablica_stan {nr,stan,odhaczone,zostaje}, gdy palec puści,
// tablica_blad {nr,blad,wzor}, plik {sciezki}, panel {otwarty}, skrzydla, a z mini aplikacji: aplikacja_gotowa {nr,wysokosc,uwagi},
// aplikacja_blad {nr,blad,start}, aplikacja_stan {nr,nazwa,stan}, aplikacja_koniec {nr,nazwa}, popros {nr,tekst}.
// Program, który klika zamiast człowieka, może wszystko wyłączyć i zaostrzyć, ale nie włączy mikrofonu, kamery, rozmowy ani widzenia ekranu, nie zmniejszy ostrożności i nie da zgody.
// Koniec stdin (Sowa się zamknęła) kończy wyspę.

import AppKit
import ImageIO
import CoreText

// ---------- pióro ----------

// Źrenica wychodzi z notcha i jest czubkiem pióra. Lot, kreska i powrót korzystają
// z tych samych punktów, więc spojrzenie nie wyprzedzi ręki nawet na długiej pętli.
// Wszędzie, także przy zapisie PNG, (0, 0) jest lewym górnym rogiem obrazu.

enum Rodzaj: String {
    case obrys, kolko, ksztalt, podkreslenie, zakreslacz, strzalka, trasa, skreslenie, numer
}

// Bursztyn to kolor dzioba, więc bez polecenia Sowa rysuje „sobą”. Kontur ma ten sam
// odcień, tylko prawie czarny: na bieli trzyma kształt, na czerni znika i zostaje sam kolor.
enum Atrament: String, CaseIterable {
    case bursztyn, bialy, czerwony, zolty, zielony, niebieski, fioletowy

    var rgb: (r: CGFloat, g: CGFloat, b: CGFloat) {
        switch self {
        case .bursztyn: return (1, 0.68, 0.23)
        case .bialy: return (1, 0.99, 0.97)
        case .czerwony: return (1, 0.29, 0.25)
        case .zolty: return (1, 0.89, 0.16)
        case .zielony: return (0.24, 0.82, 0.42)
        case .niebieski: return (0.25, 0.60, 1)
        case .fioletowy: return (0.72, 0.46, 1)
        }
    }

    func kolor(_ alfa: CGFloat = 1) -> CGColor {
        CGColor(srgbRed: rgb.r, green: rgb.g, blue: rgb.b, alpha: alfa)
    }

    var kontur: CGColor {
        let k: CGFloat = self == .bialy ? 0.13 : 0.20
        return CGColor(srgbRed: rgb.r * k, green: rgb.g * k, blue: rgb.b * k, alpha: 0.92)
    }

    var jasny: Bool { 0.30 * rgb.r + 0.59 * rgb.g + 0.11 * rgb.b > 0.62 }
}

func liczba(_ wartosc: Any?) -> CGFloat? {
    // JSONSerialization opakowuje też true i false w NSNumber.
    guard let n = wartosc as? NSNumber, CFGetTypeID(n) != CFBooleanGetTypeID(),
          n.doubleValue.isFinite else { return nil }
    return CGFloat(n.doubleValue)
}

func ramka(_ dane: [String: Any], na ekranie: CGSize) -> CGRect? {
    guard let x = liczba(dane["x"]), let y = liczba(dane["y"]),
          let w = liczba(dane["w"]), let h = liczba(dane["h"]),
          x >= 0, y >= 0, x < ekranie.width, y < ekranie.height,
          w > 0, h > 0, x + w > x, y + h > y else { return nil }
    // Najpierw ograniczamy wymiary, żeby nawet ogromna liczba z JSON nie trafiła do pętli próbkowania.
    return CGRect(x: x, y: y, width: min(w, ekranie.width - x), height: min(h, ekranie.height - y))
}

// Punkty kształtu albo trasy: [[x, y], ...]. Zły punkt wypada, reszta zostaje.
func punkty(_ dane: Any?, na ekranie: CGSize) -> [CGPoint] {
    var ps = [CGPoint]()
    for wpis in (dane as? [Any] ?? []).prefix(400) {
        guard let para = wpis as? [Any], para.count == 2, let x = liczba(para[0]), let y = liczba(para[1]) else { continue }
        let p = wGranicach(CGPoint(x: x, y: y), CGRect(origin: .zero, size: ekranie))
        if let ostatni = ps.last, odleglosc(ostatni, p) < 1 { continue }
        ps.append(p)
    }
    return ps
}

// Sowa podaje punkty wspólne dla wszystkich ekranów, liczone od lewego górnego rogu głównego; na ekranie po lewej albo wyżej są ujemne.
// Kartka zna tylko swój ekran, więc dostaje je liczone od jego rogu. Oko jest jedno: gdy leci na inny ekran, z poprzedniego schodzi.
func rozdziel(_ w: [String: Any], na ekrany: [CGRect]) -> [(czesci: [[String: Any]], cel: Bool)] {
    let t = w["t"] as? String
    func prostokat(_ d: [String: Any]) -> CGRect? {
        guard let x = liczba(d["x"]), let y = liczba(d["y"]), let w = liczba(d["w"]), let h = liczba(d["h"]) else { return nil }
        return CGRect(x: x, y: y, width: w, height: h)
    }
    func punkt(_ d: Any?) -> CGPoint? {
        guard let para = d as? [Any], para.count == 2, let x = liczba(para[0]), let y = liczba(para[1]) else { return nil }
        return CGPoint(x: x, y: y)
    }
    func miejsce(_ d: [String: Any]) -> CGPoint? {
        prostokat(d).map { CGPoint(x: $0.midX, y: $0.midY) } ?? (d["punkty"] as? [Any])?.lazy.compactMap(punkt).first
    }
    let znaki = w["znaki"] as? [[String: Any]] ?? []
    let cel: CGPoint?
    switch t {
    case "celuje": cel = miejsce(w)
    case "dziala", "pyta": cel = punkt(w["punkt"])
    case "rysuj": cel = znaki.lazy.compactMap(miejsce).first
    default: cel = nil
    }
    guard let cel, ekrany.count > 1 else { return ekrany.map { _ in ([w], false) } }
    let ktory = ekrany.firstIndex { $0.contains(cel) }
    return ekrany.indices.map { i in
        guard i == ktory else { return (t == "rysuj" ? [["t": "spoczynek"], ["t": "zmaz"]] : [["t": "spoczynek"]], false) }
        let e = ekrany[i]
        func swoje(_ d: [String: Any]) -> [String: Any] {
            var d = d
            if let r = prostokat(d)?.intersection(e), !r.isNull {
                d["x"] = r.minX - e.minX; d["y"] = r.minY - e.minY; d["w"] = r.width; d["h"] = r.height
            }
            if let ps = d["punkty"] as? [Any] { d["punkty"] = ps.compactMap(punkt).map { [$0.x - e.minX, $0.y - e.minY] } }
            if let p = punkt(d["punkt"]) { d["punkt"] = [p.x - e.minX, p.y - e.minY] }
            if let skad = d["skad"] as? [String: Any] { d["skad"] = swoje(skad) }
            return d
        }
        var moje = swoje(w)
        if t == "rysuj" { moje["znaki"] = znaki.map(swoje) }
        return ([moje], true)
    }
}

func obwiednia(_ ps: [CGPoint]) -> CGRect {
    ps.reduce(CGRect.null) { $0.union(CGRect(origin: $1, size: .zero)) }
}

func pomiedzy(_ a: CGPoint, _ b: CGPoint, _ t: CGFloat) -> CGPoint {
    CGPoint(x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t)
}

func odleglosc(_ a: CGPoint, _ b: CGPoint) -> CGFloat { hypot(b.x - a.x, b.y - a.y) }

func wGranicach(_ p: CGPoint, _ pole: CGRect) -> CGPoint {
    CGPoint(x: min(pole.maxX, max(pole.minX, p.x)), y: min(pole.maxY, max(pole.minY, p.y)))
}

// Odstępy co kilka punktów niezależnie od tego, jak gęsto policzono krzywą:
// grubość i drżenie ręki zależą od drogi, więc nie mogą zależeć od wzoru.
func rowno(_ ps: [CGPoint], co krok: CGFloat = 2.5) -> [CGPoint] {
    guard ps.count > 1 else { return ps }
    var wynik = [ps[0]], reszta = krok
    for i in 1..<ps.count {
        let a = ps[i - 1], b = ps[i], d = odleglosc(a, b)
        while d > 0 && reszta <= d {
            wynik.append(pomiedzy(a, b, reszta / d))
            reszta += krok
        }
        reszta -= d
    }
    // Koniec musi trafić dokładnie w cel, więc ostatnia próbka tuż przed nim ustępuje miejsca.
    if wynik.count > 1 && odleglosc(wynik.last!, ps.last!) < 0.6 { wynik.removeLast() }
    wynik.append(ps.last!)
    return wynik
}

// ---------- kreska ----------

// Marker ze ściętą końcówką: w pionie zostawia grubszy ślad niż w poziomie. Przyłożony zaczyna
// cieniej, a odrywany zwęża się do czubka. Zakreślacz to ta sama ręka z szeroką, przezroczystą końcówką.
struct Kreska {
    enum Slad {
        case marker
        case zakreslacz(CGFloat)
        case napis(Napis)
        case numer(Int)
    }
    static let kontur: CGFloat = 1.2
    static let grubosc: CGFloat = 4.4
    static let kolkoNumeru: CGFloat = 12.5

    let punkty: [CGPoint]
    let droga: [CGFloat]
    let szer: [CGFloat]
    let obszar: CGRect
    let slad: Slad
    let atrament: Atrament
    let znak: Int
    let pilnie: Bool

    // pilnie: dalszy ciąg tego samego znaku (grot, drugie ramię iksa). Pióro tylko przeskakuje.
    init?(_ sciezka: [CGPoint], na ekranie: CGSize, slad: Slad = .marker, atrament: Atrament = .bursztyn, znak: Int = 0,
          grubosc: CGFloat = Kreska.grubosc, faza: CGFloat = 0, zwezenie: CGFloat = 0.42, pilnie: Bool = false) {
        var zapas: CGFloat = 3
        if case .marker = slad { zapas += grubosc * 0.6 + Self.kontur }
        guard ekranie.width > 2 * zapas, ekranie.height > 2 * zapas else { return nil }
        let pole = CGRect(origin: .zero, size: ekranie).insetBy(dx: zapas, dy: zapas)
        var ps = [CGPoint](), ds = [CGFloat](), dlugosc: CGFloat = 0
        for punkt in sciezka {
            let p = wGranicach(punkt, pole)
            if let ostatni = ps.last {
                let dalej = dlugosc + odleglosc(ostatni, p)
                guard dalej > dlugosc else { continue }
                dlugosc = dalej
            }
            ps.append(p)
            ds.append(dlugosc)
        }
        guard dlugosc > 0 else { return nil }
        punkty = ps
        droga = ds
        self.slad = slad
        self.atrament = atrament
        self.znak = znak
        self.pilnie = pilnie

        let ile = ps.count
        szer = ps.indices.map { i in
            let a = ps[max(0, i - 3)], b = ps[min(ile - 1, i + 3)], d = ds[i]
            let nachylenie = abs(sin(atan2(b.y - a.y, b.x - a.x) - 0.42))
            let reka = 1 + 0.06 * sin(d / 41 + faza) + 0.035 * sin(d / 17 + 2.1 * faza)
            let wejscie = 0.70 + 0.30 * gladko(d / 12)
            let wyjscie = zwezenie + (1 - zwezenie) * gladko((dlugosc - d) / min(30, dlugosc * 0.35))
            return grubosc * (0.86 + 0.26 * nachylenie) * reka * wejscie * wyjscie
        }
        // Razem z konturem i miękkim cieniem.
        switch slad {
        case .marker: obszar = obwiednia(ps).insetBy(dx: -grubosc * 0.7 - 7, dy: -grubosc * 0.7 - 7)
        case .zakreslacz(let h): obszar = obwiednia(ps).insetBy(dx: -h * 0.2 - 3, dy: -h * 0.5 - 3)
        case .napis(let napis): obszar = napis.tabliczka.insetBy(dx: -10, dy: -11)
        case .numer: obszar = CGRect(origin: ps[ile / 2], size: .zero)
            .insetBy(dx: -2 * Self.kolkoNumeru - 8, dy: -2 * Self.kolkoNumeru - 8)
        }
    }

    // Ułamek długości, a nie liczby próbek. Na ciasnych zakrętach próbek jest więcej.
    func miejsce(_ udzial: CGFloat) -> (indeks: Int, punkt: CGPoint, szer: CGFloat) {
        let d = min(1, udzial) * droga.last!
        if d <= 0 { return (0, punkty[0], szer[0]) }
        var a = 0, b = droga.count - 1
        while a < b { let s = (a + b) / 2; if droga[s] >= d { b = s } else { a = s + 1 } }
        let i = max(1, a)
        let t = (d - droga[i - 1]) / (droga[i] - droga[i - 1])
        return (i, pomiedzy(punkty[i - 1], punkty[i], t), szer[i - 1] + (szer[i] - szer[i - 1]) * t)
    }

    func wycinek(od: CGFloat, doKonca: CGFloat) -> (punkty: [CGPoint], szer: [CGFloat]) {
        if od <= 0 && doKonca >= 1 { return (punkty, szer) }
        let a = miejsce(od), b = miejsce(doKonca)
        var ps = [a.punkt], ws = [a.szer]
        for i in a.indeks..<max(a.indeks, b.indeks) where ps.last != punkty[i] {
            ps.append(punkty[i])
            ws.append(szer[i])
        }
        ps.append(b.punkt)
        ws.append(b.szer)
        return (ps, ws)
    }

    // Ile ekranu trzeba odświeżyć, gdy koniec kreski przesunął się między tymi miejscami.
    func przybylo(_ a: CGFloat, _ b: CGFloat) -> CGRect {
        guard case .marker = slad else { return obszar }
        let luz = Self.kontur + 14
        // Zwężenie końca sięga wstecz, więc bierzemy kawałek więcej.
        return obwiednia(wycinek(od: min(a, b), doKonca: max(a, b)).punkty).insetBy(dx: -luz, dy: -luz)
    }

    var czas: Double {
        let d = Double(droga.last!)
        switch slad {
        case .marker: return pilnie ? 0.12 : min(0.62, 0.24 + d / 3200)
        case .zakreslacz: return min(0.55, 0.20 + d / 2600)
        case .napis(let napis): return min(0.75, 0.18 + Double(napis.ramka.width) / 420)
        case .numer: return 0.22
        }
    }
}

// Wstęga z czworokątów o tym samym zwrocie. Nakładają się bez dziur także na pętli i na grocie,
// a jedno wypełnienie nie zostawia szwów między nimi.
func wstega(_ ps: [CGPoint], _ ws: [CGFloat], dodatek: CGFloat = 0, w widoczne: CGRect = .infinite) -> CGPath {
    let sciezka = CGMutablePath(), n = ps.count
    guard n > 1 else { return sciezka }
    func kierunek(_ a: CGPoint, _ b: CGPoint) -> CGPoint {
        let d = max(0.0001, odleglosc(a, b))
        return CGPoint(x: (b.x - a.x) / d, y: (b.y - a.y) / d)
    }
    func kolo(_ i: Int) {
        let r = ws[i] / 2 + dodatek
        sciezka.move(to: CGPoint(x: ps[i].x + r, y: ps[i].y))
        sciezka.addArc(center: ps[i], radius: r, startAngle: 0, endAngle: 2 * .pi, clockwise: false)
        sciezka.closeSubpath()
    }
    let odcinki = (0..<n - 1).map { kierunek(ps[$0], ps[$0 + 1]) }
    let ostre = (0..<n).map { i -> Bool in
        guard i > 0, i < n - 1 else { return true }
        return odcinki[i - 1].x * odcinki[i].x + odcinki[i - 1].y * odcinki[i].y < 0.82
    }
    func brzegi(_ i: Int, _ odcinek: Int) -> (CGPoint, CGPoint) {
        let k = ostre[i] ? odcinki[odcinek] : kierunek(.zero, CGPoint(x: odcinki[i - 1].x + odcinki[i].x, y: odcinki[i - 1].y + odcinki[i].y))
        let r = ws[i] / 2 + dodatek
        return (CGPoint(x: ps[i].x - k.y * r, y: ps[i].y + k.x * r), CGPoint(x: ps[i].x + k.y * r, y: ps[i].y - k.x * r))
    }
    for i in 0..<n {
        let luz = ws[i] + dodatek + 6
        guard widoczne.isInfinite || widoczne.insetBy(dx: -luz, dy: -luz).contains(ps[i]) else { continue }
        if ostre[i] { kolo(i) }
        guard i < n - 1 else { continue }
        let a = brzegi(i, i), b = brzegi(i + 1, i)
        sciezka.addLines(between: [a.0, a.1, b.1, b.0])
        sciezka.closeSubpath()
    }
    return sciezka
}

// Ścięta końcówka zakreślacza jest zawsze tak samo pochylona. Zwrot czworokąta wyrównujemy,
// żeby przy powrocie w lewo pas nie wyciął dziury w poprzednim.
func pas(_ ps: [CGPoint], wysokosc h: CGFloat) -> CGPath {
    let sciezka = CGMutablePath(), v = CGPoint(x: h * 0.09, y: -h / 2)
    for i in 1..<max(1, ps.count) {
        let a = ps[i - 1], b = ps[i]
        var rogi = [CGPoint(x: a.x + v.x, y: a.y + v.y), CGPoint(x: b.x + v.x, y: b.y + v.y),
                    CGPoint(x: b.x - v.x, y: b.y - v.y), CGPoint(x: a.x - v.x, y: a.y - v.y)]
        if v.x * (b.y - a.y) - v.y * (b.x - a.x) < 0 { rogi.reverse() }
        sciezka.addLines(between: rogi)
        sciezka.closeSubpath()
    }
    return sciezka
}

// ---------- napis ----------

// Podpis pisze to samo pióro: przebiega nad literami, a one odsłaniają się za nim.
struct Napis {
    static let kroj = "Noteworthy-Bold"
    static let krojCyfr = "ChalkboardSE-Bold"
    static let stopien: CGFloat = 21
    static let odstep: CGFloat = 0.6
    static let najszerszy: CGFloat = 250
    static let coWiersz: CGFloat = 28 // tabliczka 25 i wąska przerwa, żeby dwa wiersze nie sklejały się widocznym szwem
    let linia: CTLine
    let ramka: CGRect
    let poziom: CGFloat // linia pisma od góry ekranu

    static func linia(_ tekst: String, kroj: String = Napis.kroj, stopien: CGFloat = Napis.stopien) -> CTLine {
        let klucz = NSAttributedString.Key(kCTFontAttributeName as String)
        let calosc = NSMutableAttributedString(string: tekst, attributes: [
            klucz: CTFontCreateWithName(kroj as CFString, stopien, nil),
            NSAttributedString.Key(kCTKernAttributeName as String): tekst.count > 1 ? odstep : 0,
            NSAttributedString.Key(kCTForegroundColorFromContextAttributeName as String): true
        ])
        // Cyfry w kroju podpisów są cieńsze od liter, a cena ma być czytelna tak samo jak słowo obok.
        if kroj == Napis.kroj {
            let cyfry = CTFontCreateWithName(krojCyfr as CFString, stopien * 0.9, nil)
            for (i, znak) in tekst.utf16.enumerated() where (48...57).contains(znak) {
                calosc.addAttribute(klucz, value: cyfry, range: NSRange(location: i, length: 1))
            }
        }
        return CTLineCreateWithAttributedString(calosc)
    }

    static func rozmiar(_ linia: CTLine) -> CGSize {
        CGSize(width: ceil(CTLineGetTypographicBounds(linia, nil, nil, nil)), height: 25)
    }

    // Najwyżej dwa wiersze, łamane tak, żeby były podobnej długości.
    static func wiersze(_ tekst: String) -> [String] {
        let slowa = tekst.split(whereSeparator: \.isWhitespace).map(String.init)
        func szer(_ s: String) -> CGFloat { rozmiar(linia(s)).width }
        func skroc(_ s: String) -> String {
            guard szer(s) > najszerszy else { return s }
            var t = s
            while t.count > 1 && szer(t + "…") > najszerszy { t.removeLast() }
            return t.trimmingCharacters(in: .whitespaces) + "…"
        }
        guard !slowa.isEmpty else { return [] }
        let calosc = slowa.joined(separator: " ")
        if szer(calosc) <= 230 || slowa.count == 1 { return [skroc(calosc)] }
        let podzialy = (1..<slowa.count).map { (slowa[..<$0].joined(separator: " "), slowa[$0...].joined(separator: " ")) }
        let najlepszy = podzialy.min { max(szer($0.0), szer($0.1)) < max(szer($1.0), szer($1.1)) }!
        if szer(najlepszy.0) <= najszerszy { return [najlepszy.0, skroc(najlepszy.1)] }
        // Za długo na dwa równe wiersze: pierwszy bierze, ile zmieści, drugi kończy się wielokropkiem.
        let ile = podzialy.lastIndex { szer($0.0) <= najszerszy } ?? 0
        return [skroc(podzialy[ile].0), skroc(podzialy[ile].1)]
    }

    init(_ linia: CTLine, w ramka: CGRect) {
        self.linia = linia
        self.ramka = ramka
        poziom = ramka.minY + 19
    }

    static let brzeg: CGFloat = 9
    var tabliczka: CGRect { ramka.insetBy(dx: -Self.brzeg, dy: 0) }

    var sciezka: [CGPoint] {
        let srodek = ramka.midY + 1, ile = max(2, Int(ramka.width / 2.5))
        return (0...ile).map { i in
            let x = CGFloat(i) / CGFloat(ile) * ramka.width
            return CGPoint(x: ramka.minX + x, y: srodek - 4.5 * sin(x / 3.6))
        }
    }

    // Czarna otoczka źrenicy rozciąga się za piórem w tabliczkę. Jest z tego samego materiału co wyspa,
    // więc podpis czyta się na tekście, na zdjęciu i na bieli, a litery mają kolor swojego znaku.
    func narysuj(w c: CGContext, atrament: Atrament, od: CGFloat, doKonca: CGFloat) {
        c.saveGState()
        defer { c.restoreGState() }
        let x0 = ramka.minX - 9 + od * (ramka.width + 9), x1 = ramka.minX + 9 + doKonca * ramka.width
        let pole = CGRect(x: x0, y: ramka.minY, width: max(18, x1 - x0), height: 25)
        let tabliczka = CGPath(roundedRect: pole, cornerWidth: 9, cornerHeight: 9, transform: nil)
        c.saveGState()
        c.setShadow(offset: CGSize(width: 0, height: -2), blur: 7, color: CGColor(gray: 0, alpha: 0.33))
        c.setFillColor(gray: 0.015, alpha: 1)
        c.addPath(tabliczka); c.fillPath()
        c.restoreGState()
        c.setStrokeColor(gray: 1, alpha: 0.2)
        c.setLineWidth(0.65)
        c.addPath(tabliczka); c.strokePath()
        c.clip(to: CGRect(x: ramka.minX + od * ramka.width, y: pole.minY - 4, width: max(0, x1 - 9 - ramka.minX - od * ramka.width + (doKonca >= 1 ? 6 : 0)), height: 33))
        litery(linia, w: c, x: ramka.minX, y: poziom - 0.5, kolor: atrament.kolor())
    }
}

func litery(_ linia: CTLine, w c: CGContext, x: CGFloat, y: CGFloat, kolor: CGColor) {
    c.textMatrix = CGAffineTransform(scaleX: 1, y: -1)
    c.setTextDrawingMode(.fill)
    c.setFillColor(kolor)
    c.textPosition = CGPoint(x: x, y: y)
    CTLineDraw(linia, c)
}

// Jak gęsto jest na ekranie: siatka cyfr 0-9 od Sowy, która widzi zrzut. Podpis siada tam, gdzie pusto.
struct Gestosc {
    let wiersze: [[CGFloat]]

    init?(_ dane: Any?) {
        guard let linie = dane as? [String], let ile = linie.first?.count, ile > 0,
              linie.allSatisfy({ $0.count == ile && $0.allSatisfy(\.isASCII) && $0.allSatisfy(\.isNumber) }) else { return nil }
        wiersze = linie.map { $0.map { CGFloat($0.wholeNumberValue ?? 0) / 9 } }
    }

    // Kratki pod samym znakiem się nie liczą: zahaczają o niego, a podpis i tak stoi obok.
    func srednia(_ r: CGRect, na ekranie: CGSize, bez znak: CGRect = .null) -> CGFloat {
        let kx = CGFloat(wiersze[0].count) / ekranie.width, ky = CGFloat(wiersze.count) / ekranie.height
        let s = CGRect(x: r.minX * kx, y: r.minY * ky, width: r.width * kx, height: r.height * ky)
        var suma: CGFloat = 0
        for y in max(0, Int(s.minY))..<min(wiersze.count, Int(ceil(s.maxY))) {
            for x in max(0, Int(s.minX))..<min(wiersze[0].count, Int(ceil(s.maxX))) {
                // Kratka liczy się tyle, ile jej naprawdę przykryje podpis.
                let kratka = CGRect(x: x, y: y, width: 1, height: 1), c = kratka.intersection(s)
                if !znak.intersects(r) && kratka.applying(CGAffineTransform(scaleX: 1 / kx, y: 1 / ky)).intersects(znak) { continue }
                suma += wiersze[y][x] * c.width * c.height
            }
        }
        return suma / max(0.01, s.width * s.height)
    }
}

// Osiem miejsc wokół znaku. Wygrywa to, które niczego nie zasłania; przy remisie bliżej początku czytania.
func miejsceNapisu(_ rozmiar: CGSize, przy r: CGRect, na ekranie: CGSize, zajete: [CGRect], kreski: [CGPoint],
                   gestosc: Gestosc?, omijaj: CGRect = .null) -> CGRect {
    let w = rozmiar.width, h = rozmiar.height, d: CGFloat = 9
    var opcje = [(r.midX - w / 2, r.minY - h - d), (r.maxX + d, r.midY - h / 2), (r.midX - w / 2, r.maxY + d),
                 (r.minX - w - d, r.midY - h / 2), (r.minX, r.minY - h - d), (r.maxX - w, r.minY - h - d),
                 (r.minX, r.maxY + d), (r.maxX - w, r.maxY + d), (r.maxX + d, r.minY), (r.minX - w - d, r.minY)]
    // Znak wielki jak okno nie ma nic obok siebie: podpis wchodzi do środka, pod górny brzeg.
    opcje += [(r.midX - w / 2, r.minY + 16), (r.midX - w / 2, r.maxY - h - 16)]
    // Rzecz pod samym notchem (karty, pasek adresu) dostaje podpis dopiero pod odpowiedzią.
    if omijaj.intersects(r.insetBy(dx: -w, dy: -h - d)) { opcje.append((r.midX - w / 2, omijaj.maxY + 6)) }
    let pole = CGRect(origin: .zero, size: ekranie).insetBy(dx: 10, dy: 8)
    var najlepsze = CGRect.null, wynik = CGFloat.infinity
    for (i, o) in opcje.enumerated() {
        let x = min(max(o.0, pole.minX), max(pole.minX, pole.maxX - w)), y = min(max(o.1, pole.minY), max(pole.minY, pole.maxY - h))
        let ramka = CGRect(x: x, y: y, width: w, height: h)
        var kara = CGFloat(i) * 0.03 + hypot(x - o.0, y - o.1) * 0.01 + (i >= 10 ? 0.6 : 0)
        let luzno = ramka.insetBy(dx: -4, dy: -3)
        for z in zajete {
            let wspolne = z.intersection(luzno)
            if !wspolne.isNull { kara += 1 + 4 * wspolne.width * wspolne.height / (w * h) }
        }
        let najechane = kreski.filter { luzno.contains($0) }.count
        if najechane > 0 { kara += min(3, 1.2 + 0.4 * CGFloat(najechane)) }
        if let gestosc { kara += 3 * gestosc.srednia(ramka, na: ekranie, bez: r) }
        if kara < wynik { (najlepsze, wynik) = (ramka, kara) }
    }
    return najlepsze
}

// ---------- kształty ----------

// Ręka lekko odchyla się od prostych boków. Faza wynika z położenia ramki,
// więc ponowne wskazanie tego samego miejsca daje dokładnie ten sam gest.
func obrys(_ r: CGRect, faza: CGFloat) -> [CGPoint] {
    let odstep = 7.5 + min(2.5, min(r.width, r.height) * 0.012)
    let pole = r.insetBy(dx: -odstep, dy: -odstep)
    let rogi = [CGPoint(x: pole.minX, y: pole.minY), CGPoint(x: pole.maxX, y: pole.minY),
                CGPoint(x: pole.maxX, y: pole.maxY), CGPoint(x: pole.minX, y: pole.maxY)]
    let promien = 14 + min(8, min(r.width, r.height) * 0.04)

    // W każdym rogu dłoń trochę wcześniej zaczyna lub kończy skręt.
    func styczna(_ i: Int, _ krok: Int) -> CGPoint {
        let a = rogi[i], b = rogi[(i + krok + 4) % 4]
        let zasieg = promien + 3 * sin(faza + CGFloat(3 * i + krok))
        return pomiedzy(a, b, min(0.5, zasieg / odleglosc(a, b)))
    }
    var petla = [CGPoint]()
    for i in 0..<4 {
        let j = (i + 1) % 4
        let a = styczna(i, 1), b = styczna(j, -1), c = styczna(j, 1)
        petla.append(a)
        for k in 0...16 {
            let t = CGFloat(k) / 16
            petla.append(pomiedzy(pomiedzy(b, rogi[j], t), pomiedzy(rogi[j], c, t), t))
        }
    }
    petla.append(petla[0])
    let gladka = rowno(petla)

    // Początek i koniec mijają się na górnym łuku, jak przy szybkim zakreśleniu ręką.
    // Luz mierzymy od najbliższego punktu ramki, żeby nawet w ciasnym skręcie nie zahaczyć o jej narożnik.
    let start = Int(r.width * 0.06 / 2.5), ile = gladka.count - 1
    let nadmiar = min(9, max(4, Int(r.width / 14)))
    return (0...ile + nadmiar).map { i in
        let p = gladka[(start + i) % ile]
        let t = CGFloat(i) / CGFloat(ile)
        let zakladka = max(0, 1 - CGFloat(ile + nadmiar - i) / CGFloat(2 * nadmiar))
        let q = CGPoint(x: p.x + 0.7 * sin(4 * .pi * t + faza), y: p.y + 0.7 * cos(6 * .pi * t + faza))
        let brzeg = wGranicach(q, r), d = odleglosc(brzeg, q)
        // Koniec wychodzi lekko na zewnątrz, więc widać, że pętlę zamknęła ręka.
        return pomiedzy(brzeg, q, (max(6.5, d) + 3.6 * zakladka * zakladka) / max(d, 0.01))
    }
}

// Owal opisany na ramce. Przy długim wierszu tekstu boki prawie się prostują, żeby nie zjadł sąsiadów.
// Ile jest wolnego miejsca w tym samym wierszu do najbliższego innego znaku.
func luzObok(_ r: CGRect, inne: [CGRect]) -> (lewo: CGFloat, prawo: CGFloat) {
    let wiersz = inne.filter { $0.minY < r.maxY && $0.maxY > r.minY }
    return (wiersz.filter { $0.midX < r.minX }.map { max(0, r.minX - $0.maxX) }.min() ?? .infinity,
            wiersz.filter { $0.midX > r.maxX }.map { max(0, $0.minX - r.maxX) }.min() ?? .infinity)
}

func kolko(_ r: CGRect, faza: CGFloat, obok: (lewo: CGFloat, prawo: CGFloat) = (.infinity, .infinity)) -> [CGPoint] {
    let n: CGFloat = 2.35, luz: CGFloat = 5
    let krotszy = min(r.width, r.height), dluzszy = max(r.width, r.height)
    let a = dluzszy / 2 + min(dluzszy * 0.17, krotszy * 0.55 + 8)
    let b = krotszy / 2 / pow(1 - pow(dluzszy / 2 / a, n), 1 / n)
    let rx = (r.width >= r.height ? a : b) + luz, ry = (r.width >= r.height ? b : a) + luz
    let obrot = -0.02 + 0.012 * sin(faza)
    let surowe = (0...220).map { i -> CGPoint in
        let t = CGFloat(i) / 220, kat = -2.15 + t * (2 * .pi + 0.42)
        // Spirala: ręka zaczyna minimalnie ciaśniej, a kończy szerzej i mija początek.
        let skala = 0.985 + 0.05 * t + 0.008 * sin(3 * kat + faza)
        let cx = cos(kat), sy = sin(kat)
        let x = rx * skala * (cx < 0 ? -1 : 1) * pow(abs(cx), 2 / n), y = ry * skala * (sy < 0 ? -1 : 1) * pow(abs(sy), 2 / n)
        return CGPoint(x: r.midX + x * cos(obrot) - y * sin(obrot), y: r.midY + x * sin(obrot) + y * cos(obrot))
    }
    // Gdy tuż obok stoi inny znak (skreślona cena przy nowej), kółko zatrzymuje się w połowie przerwy, zamiast na niego wchodzić.
    let lewy = surowe.map(\.x).min()!, prawy = surowe.map(\.x).max()!
    let wLewo = min(1, (r.width / 2 + max(3.5, obok.lewo / 2)) / (r.midX - lewy)), wPrawo = min(1, (r.width / 2 + max(3.5, obok.prawo / 2)) / (prawy - r.midX))
    return rowno(surowe.map { CGPoint(x: r.midX + ($0.x - r.midX) * ($0.x < r.midX ? wLewo : wPrawo), y: $0.y) })
}

// Rogi z punktów modelu: ostry róg zostaje rogiem, tylko lekko zaokrąglonym, a łagodny skręt staje się łukiem.
func zaokraglone(_ ps: [CGPoint], zamkniete: Bool) -> [CGPoint] {
    let n = ps.count
    guard n > 2 else { return rowno(ps) }
    var wynik = zamkniete ? [] : [ps[0]]
    for i in zamkniete ? 0..<n : 1..<n - 1 {
        let a = ps[(i + n - 1) % n], p = ps[i], b = ps[(i + 1) % n]
        let da = max(0.01, odleglosc(a, p)), db = max(0.01, odleglosc(p, b))
        let zgodnosc = ((p.x - a.x) * (b.x - p.x) + (p.y - a.y) * (b.y - p.y)) / (da * db)
        let zasieg = zgodnosc > 0.55 ? CGFloat.infinity : 13
        let poczatek = pomiedzy(p, a, min(zasieg, da / 2) / da), koniec = pomiedzy(p, b, min(zasieg, db / 2) / db)
        for k in 0...12 {
            let t = CGFloat(k) / 12
            wynik.append(pomiedzy(pomiedzy(poczatek, p, t), pomiedzy(p, koniec, t), t))
        }
    }
    wynik.append(zamkniete ? wynik[0] : ps[n - 1])
    return rowno(wynik)
}

func ksztalt(_ ps: [CGPoint], faza: CGFloat) -> [CGPoint] {
    let petla = Array(zaokraglone(ps, zamkniete: true).dropLast()), n = petla.count
    guard n > 8 else { return [] }
    let pole = petla.indices.reduce(CGFloat(0)) { suma, i in
        let a = petla[i], b = petla[(i + 1) % n]
        return suma + a.x * b.y - b.x * a.y
    }
    let strona: CGFloat = pole > 0 ? 1 : -1
    // Zaczynamy od lewej góry, jak przy pisaniu. Kreska idzie tuż za krawędzią, więc nie zakrywa tego, co obrysowuje.
    let r = obwiednia(petla)
    let start = petla.indices.min { odleglosc(petla[$0], CGPoint(x: r.minX, y: r.minY)) < odleglosc(petla[$1], CGPoint(x: r.minX, y: r.minY)) }!
    let nadmiar = min(8, n / 6)
    return (0...n + nadmiar).map { i in
        let j = (start + i) % n, a = petla[(j + n - 2) % n], b = petla[(j + 2) % n], p = petla[j]
        let d = max(0.01, odleglosc(a, b)), t = CGFloat(i) / CGFloat(n)
        let zakladka = max(0, 1 - CGFloat(n + nadmiar - i) / CGFloat(2 * nadmiar + 1))
        let luz = strona * (4.2 + 0.6 * sin(5 * .pi * t + faza) + 3.4 * zakladka * zakladka)
        return CGPoint(x: p.x + (b.y - a.y) / d * luz, y: p.y - (b.x - a.x) / d * luz)
    }
}

func podkreslenie(_ r: CGRect, faza: CGFloat) -> [CGPoint] {
    let ile = max(8, Int(ceil(r.width / 2.5)))
    return (0...ile).map { i in
        let t = CGFloat(i) / CGFloat(ile), x = r.minX + t * r.width
        // Ręka idzie lekko w górę i na końcu odrywa się w prawo.
        let dy = 0.9 * sin(1.5 * .pi * t + faza) + 0.3 * sin(x / 23 + faza) - min(3, r.width * 0.012) * t
        return CGPoint(x: x, y: r.maxY + 7 + dy)
    }
}

// Jeden wiersz to jedno pociągnięcie. Wyższy blok jedzie wężykiem, wiersz po wierszu.
func zakreslenie(_ r: CGRect, faza: CGFloat) -> (slad: [CGPoint], wysokosc: CGFloat) {
    let ile = r.height > 42 ? max(2, Int(round(r.height / 24))) : 1
    let h = r.height / CGFloat(ile)
    var slad = [CGPoint]()
    for i in 0..<ile {
        let y = r.minY + h * (CGFloat(i) + 0.5)
        let konce = i % 2 == 0 ? (r.minX - 3, r.maxX + 3) : (r.maxX + 3, r.minX - 3)
        for k in 0...12 {
            let t = CGFloat(k) / 12
            slad.append(CGPoint(x: konce.0 + (konce.1 - konce.0) * t, y: y + 0.7 * sin(2.6 * t + faza + CGFloat(i)) - 0.5 * t))
        }
    }
    return (slad, ile == 1 ? h + 5 : h + 1.5)
}

// Miejsce, w którym prosta ze środka ramki w stronę celu wychodzi na zewnątrz, z luzem na kreskę.
func brzeg(_ r: CGRect, wStrone p: CGPoint, luz: CGFloat) -> CGPoint {
    let dx = p.x - r.midX, dy = p.y - r.midY, d = hypot(dx, dy)
    guard d > 0 else { return CGPoint(x: r.midX, y: r.minY - luz) }
    let t = min(abs(dx) > 0 ? (r.width / 2 + luz) / abs(dx) : .infinity, abs(dy) > 0 ? (r.height / 2 + luz) / abs(dy) : .infinity)
    return CGPoint(x: r.midX + dx * t, y: r.midY + dy * t)
}

// Od rzeczy do rzeczy: jeden łuk, wygięty w górę, żeby nie biegł po tekście między nimi.
func luk(_ a: CGRect, _ b: CGRect) -> [CGPoint] {
    let srodekA = CGPoint(x: a.midX, y: a.midY), srodekB = CGPoint(x: b.midX, y: b.midY)
    let d = odleglosc(srodekA, srodekB)
    guard d > 0 else { return [] }
    let ugiecie = min(70, d * 0.17), s = pomiedzy(srodekA, srodekB, 0.5)
    var normalna = CGPoint(x: -(srodekB.y - srodekA.y) / d, y: (srodekB.x - srodekA.x) / d)
    if normalna.y > 0 || (normalna.y == 0 && normalna.x < 0) { normalna = CGPoint(x: -normalna.x, y: -normalna.y) }
    let szczyt = CGPoint(x: s.x + normalna.x * ugiecie * 2, y: s.y + normalna.y * ugiecie * 2)
    let start = brzeg(a, wStrone: szczyt, luz: 8), koniec = brzeg(b, wStrone: szczyt, luz: 8)
    return rowno((0...60).map { i in
        let t = CGFloat(i) / 60
        return pomiedzy(pomiedzy(start, szczyt, t), pomiedzy(szczyt, koniec, t), t)
    })
}

func grot(_ trzon: [CGPoint], grubosc: CGFloat, faza: CGFloat) -> [CGPoint] {
    guard let czubek = trzon.last, trzon.count > 1 else { return [] }
    // Kierunek z ostatnich kilkunastu punktów łuku, nie z samej końcówki, bo ta drży.
    let przed = trzon.last { odleglosc($0, czubek) >= 9 } ?? trzon[0]
    let kat = atan2(przed.y - czubek.y, przed.x - czubek.x)
    let dlugosc = min(odleglosc(trzon[0], czubek) * 0.55, 9 + 1.9 * grubosc)
    func ramie(_ odchylenie: CGFloat, _ d: CGFloat) -> CGPoint {
        CGPoint(x: czubek.x + d * cos(kat + odchylenie), y: czubek.y + d * sin(kat + odchylenie))
    }
    let a = ramie(0.55 + 0.03 * sin(faza), dlugosc), b = ramie(-0.52, dlugosc * 0.96)
    return Array(rowno([a, czubek]).dropLast()) + rowno([czubek, b])
}

// Promień od środka ramki w stronę notcha kończy się na pierwszym boku.
// Przy samej krawędzi ekranu wybieramy dostępny bok, żeby zostało miejsce na grot.
struct Podejscie {
    static let luz: CGFloat = 5
    let czubek: CGPoint
    let kierunek: CGPoint
    let dlugosc: CGFloat
    let strona: CGFloat // w którą stronę wygiąć trzon, żeby dochodził do brzegu bardziej na wprost

    init(_ cel: CGRect, na ekranie: CGSize) {
        let r = cel.insetBy(dx: -Self.luz, dy: -Self.luz)
        let dx = ekranie.width / 2 - r.midX, dy = -r.midY
        let bok = dx >= 0 ? r.maxX : r.minX
        let miejsceZBoku = dx >= 0 ? ekranie.width - bok : bok
        let zBoku = abs(dx) * r.height > abs(dy) * r.width
        var wektor: CGPoint, naWprost: CGPoint
        // Nie wchodzimy w ramkę skrzydłem grotu przy bardzo płaskim kącie.
        if (zBoku || r.minY < 34) && miejsceZBoku >= 34 {
            let y = zBoku ? r.midY + dy * (r.width / 2) / abs(dx) : r.midY
            czubek = CGPoint(x: bok, y: y)
            let x = max(abs(dx), abs(dy) * 0.65)
            wektor = CGPoint(x: dx >= 0 ? x : -x, y: y < 34 ? 0 : dy)
            naWprost = CGPoint(x: dx >= 0 ? 1 : -1, y: 0)
        } else if r.minY >= 34 {
            let x = r.midX + dx * (r.height / 2) / abs(dy)
            czubek = CGPoint(x: min(r.maxX, max(r.minX, x)), y: r.minY)
            wektor = CGPoint(x: dx, y: -max(abs(dy), abs(dx) * 0.65))
            naWprost = CGPoint(x: 0, y: -1)
        } else {
            czubek = CGPoint(x: r.midX, y: r.maxY)
            wektor = CGPoint(x: 0, y: 1)
            naWprost = wektor
        }
        let d = hypot(wektor.x, wektor.y)
        kierunek = d > 0 ? CGPoint(x: wektor.x / d, y: wektor.y / d) : CGPoint(x: 1, y: 0)
        strona = kierunek.x * naWprost.y - kierunek.y * naWprost.x < 0 ? -1 : 1
        let doGory = kierunek.y < 0 ? (czubek.y - 8) / -kierunek.y : 92
        let doBoku = kierunek.x < 0 ? czubek.x - 8 : ekranie.width - czubek.x - 8
        let miejsce = kierunek.x == 0 ? 92 : doBoku / abs(kierunek.x)
        dlugosc = max(0, min(92, max(44, d * 0.55), doGory, miejsce))
    }

    func trzon(faza: CGFloat) -> [CGPoint] {
        rowno((0...36).map { i in
            let t = CGFloat(i) / 36, wstecz = dlugosc * (1 - t)
            let wBok = strona * sin(.pi * t) * dlugosc * (0.10 + 0.02 * sin(faza))
            return CGPoint(x: czubek.x + kierunek.x * wstecz - kierunek.y * wBok,
                           y: czubek.y + kierunek.y * wstecz + kierunek.x * wBok)
        })
    }
}

// Zwykle strzałka przylatuje od notcha, skąd wychodzi pióro. Gdy przecięłaby inny znak albo wyszła za ekran,
// szukamy strony, z której dojście jest wolne.
func dojscie(_ r: CGRect, na ekranie: CGSize, inne: [CGRect], faza: CGFloat) -> [CGPoint] {
    let odNotcha = Podejscie(r, na: ekranie)
    let pole = CGRect(origin: .zero, size: ekranie).insetBy(dx: 14, dy: 14), ciasne = inne.map { $0.insetBy(dx: -12, dy: -12) }
    func przeszkody(_ ps: [CGPoint]) -> Int { ps.filter { p in !pole.contains(p) || ciasne.contains { $0.contains(p) } }.count }
    let zwykle = odNotcha.trzon(faza: faza)
    if odNotcha.dlugosc >= 40 && przeszkody(zwykle) == 0 { return zwykle }
    let srodek = CGPoint(x: r.midX, y: r.midY), glowny = atan2(odNotcha.kierunek.y, odNotcha.kierunek.x)
    let inneStrony = [0.6, -0.6, 1.2, -1.2, 1.9, -1.9, 2.6, -2.6, .pi].map { (kat: CGFloat) -> [CGPoint] in
        let k = CGPoint(x: cos(glowny + kat), y: sin(glowny + kat))
        let czubek = brzeg(r, wStrone: CGPoint(x: srodek.x + k.x * 1000, y: srodek.y + k.y * 1000), luz: Podejscie.luz)
        let wygiecie: CGFloat = kat < 0 ? -7 : 7
        return rowno((0...36).map { i in
            let t = CGFloat(i) / 36, wstecz = 74 * (1 - t), wBok = wygiecie * sin(.pi * t)
            return CGPoint(x: czubek.x + k.x * wstecz - k.y * wBok, y: czubek.y + k.y * wstecz + k.x * wBok)
        })
    }
    let najlepsza = inneStrony.min { przeszkody($0) < przeszkody($1) }!
    return przeszkody(najlepsza) < przeszkody(zwykle) || odNotcha.dlugosc < 40 ? najlepsza : zwykle
}

// Znaki od Sowy zamieniają się w kreski: strzałka to trzon i grot, podpis to osobna kreska na wiersz.
// Najpierw powstają wszystkie znaki, a dopiero potem podpisy, bo podpis musi ominąć każdy z nich.
func kreski(_ dane: Any?, na ekranie: CGSize, gestosc: Gestosc? = nil, omijaj: CGRect = .null) -> [Kreska] {
    guard let lista = dane as? [Any] else { return [] }
    struct Gotowy { var kreski: [Kreska]; let podpis: String; let przy: CGRect; let zajete: CGRect; let atrament: Atrament }
    var gotowe = [Gotowy](), numer = 0
    let miejsca = lista.map { wpis -> CGRect in
        guard let znak = wpis as? [String: Any] else { return .null }
        return ramka(znak, na: ekranie) ?? obwiednia(punkty(znak["punkty"], na: ekranie))
    }
    for (ktory, wpis) in lista.enumerated() {
        guard let znak = wpis as? [String: Any], let nazwa = znak["rodzaj"] as? String, let rodzaj = Rodzaj(rawValue: nazwa) else { continue }
        let atrament = (znak["kolor"] as? String).flatMap(Atrament.init(rawValue:)) ?? .bursztyn
        let ps = punkty(znak["punkty"], na: ekranie), id = gotowe.count
        guard let r = ramka(znak, na: ekranie) ?? (ps.count > 1 ? obwiednia(ps).insetBy(dx: -0.5, dy: -0.5) : nil) else { continue }
        let faza = 3 * sin(0.31 * r.minX + 0.73 * r.minY)
        let grubosc = min(5.2, 3.8 + min(r.width, r.height) * 0.009)
        func marker(_ slad: [CGPoint], _ g: CGFloat? = nil, zwezenie: CGFloat = 0.42, pilnie: Bool = false) -> Kreska? {
            Kreska(slad, na: ekranie, atrament: atrament, znak: id, grubosc: g ?? grubosc, faza: faza, zwezenie: zwezenie, pilnie: pilnie)
        }
        var czesci = [Kreska?](), przy = r
        let pozostale = miejsca.indices.filter { $0 != ktory && !miejsca[$0].isNull && !miejsca[$0].contains(r) }.map { miejsca[$0] }
        switch rodzaj {
        case .obrys: czesci = [marker(obrys(r, faza: faza))]
        case .kolko: czesci = [marker(kolko(r, faza: faza, obok: luzObok(r, inne: pozostale)))]
        case .ksztalt:
            guard ps.count > 2 else { continue }
            czesci = [marker(ksztalt(ps, faza: faza))]
        case .podkreslenie: czesci = [marker(podkreslenie(r, faza: faza), 4.6)]
        case .zakreslacz:
            let z = zakreslenie(r, faza: faza)
            czesci = [Kreska(z.slad, na: ekranie, slad: .zakreslacz(z.wysokosc), atrament: atrament, znak: id)]
        case .strzalka:
            let trzon: [CGPoint]
            if let skad = (znak["skad"] as? [String: Any]).flatMap({ ramka($0, na: ekranie) }) { trzon = luk(skad, r) }
            else if ps.count > 1 { trzon = zaokraglone(ps, zamkniete: false) }
            else { trzon = dojscie(r, na: ekranie, inne: pozostale, faza: faza) }
            guard trzon.count > 1 else { continue }
            czesci = [marker(trzon, 4.8, zwezenie: 0.85), marker(grot(trzon, grubosc: 4.8, faza: faza), 4.8, zwezenie: 0.7, pilnie: true)]
            // Podpis stoi na początku strzałki, więc od niego się wychodzi, a kończy na celu.
            przy = CGRect(origin: trzon[0], size: .zero).insetBy(dx: -3, dy: -3)
        case .trasa:
            guard ps.count > 1 else { continue }
            czesci = [marker(zaokraglone(ps, zamkniete: false), 5.2)]
            przy = CGRect(origin: ps.last!, size: .zero).insetBy(dx: -6, dy: -6)
        case .skreslenie:
            if r.height <= 46 {
                let obok = luzObok(r, inne: pozostale), lewo = obok.lewo < 20 ? 0 : CGFloat(6), prawo = obok.prawo < 20 ? 0 : CGFloat(6)
                let kreska = (0...20).map { i -> CGPoint in
                    let t = CGFloat(i) / 20
                    return CGPoint(x: r.minX - lewo + t * (r.width + lewo + prawo), y: r.midY + 2.5 - 4 * t + 0.8 * sin(5 * t + faza))
                }
                czesci = [marker(rowno(kreska))]
            } else {
                let s = r.insetBy(dx: r.width * 0.08, dy: r.height * 0.08)
                func ramie(_ a: CGPoint, _ b: CGPoint) -> [CGPoint] {
                    rowno((0...20).map { i in
                        let t = CGFloat(i) / 20, p = pomiedzy(a, b, t)
                        return CGPoint(x: p.x + 3 * sin(.pi * t), y: p.y)
                    })
                }
                czesci = [marker(ramie(CGPoint(x: s.minX, y: s.minY), CGPoint(x: s.maxX, y: s.maxY)), 5.4),
                          marker(ramie(CGPoint(x: s.maxX, y: s.minY), CGPoint(x: s.minX, y: s.maxY)), 5.4, pilnie: true)]
            }
        case .numer:
            numer += 1
            let k = Kreska.kolkoNumeru + 4
            // Przycisk dostaje numer na rogu, a goły tekst obok, bo na rogu numer zasłoniłby pierwszą literę.
            let rog = r.height < 30 ? CGPoint(x: r.minX - 19, y: r.midY) : CGPoint(x: r.minX - 5, y: r.minY - 5)
            let srodek = wGranicach(rog, CGRect(origin: .zero, size: ekranie).insetBy(dx: k, dy: k))
            let kolo = (0...12).map { i -> CGPoint in
                let kat = CGFloat(i) / 12 * 2 * .pi - 0.5 * .pi
                return CGPoint(x: srodek.x + 4 * cos(kat), y: srodek.y + 4 * sin(kat))
            }
            czesci = [Kreska(kolo, na: ekranie, slad: .numer(numer), atrament: atrament, znak: id)]
        }
        let calosc = czesci.compactMap { $0 }
        guard calosc.count == czesci.count else { continue }
        let slad = calosc.reduce(CGRect.null) { $0.union($1.obszar.insetBy(dx: 7, dy: 7)) }
        if rodzaj != .strzalka && rodzaj != .trasa { przy = przy.union(slad) }
        gotowe.append(Gotowy(kreski: calosc, podpis: (znak["podpis"] as? String ?? "").trimmingCharacters(in: .whitespacesAndNewlines),
                             przy: przy, zajete: rodzaj == .strzalka || rodzaj == .trasa ? r : r.union(slad), atrament: atrament))
    }

    let slady = gotowe.flatMap(\.kreski).flatMap { k in stride(from: 0, to: k.punkty.count, by: 3).map { k.punkty[$0] } }
    var zajete = omijaj.isNull ? [] : [omijaj]
    let podpisane = gotowe.indices.filter { !gotowe[$0].podpis.isEmpty }
    for i in podpisane {
        let g = gotowe[i], wiersze = Napis.wiersze(g.podpis).map { Napis.linia($0) }
        let rozmiary = wiersze.map(Napis.rozmiar)
        guard let w = rozmiary.map(\.width).max(), w > 0 else { continue }
        let blok = CGSize(width: w + 2 * Napis.brzeg, height: Napis.coWiersz * CGFloat(wiersze.count) - 3)
        let inne = gotowe.indices.filter { $0 != i }.map { gotowe[$0].zajete } + zajete + (g.przy == g.zajete ? [] : [g.zajete])
        let miejsce = miejsceNapisu(blok, przy: g.przy, na: ekranie, zajete: inne, kreski: slady, gestosc: gestosc, omijaj: omijaj)
        zajete.append(miejsce)
        // Obok znaku wiersze dosuwają się do niego, nad nim i pod nim stoją na środku.
        let wyrownanie: CGFloat = miejsce.minX >= g.przy.maxX ? 0 : miejsce.maxX <= g.przy.minX ? 1 : 0.5
        for (n, linia) in wiersze.enumerated() {
            let ramka = CGRect(x: miejsce.minX + Napis.brzeg + (w - rozmiary[n].width) * wyrownanie, y: miejsce.minY + Napis.coWiersz * CGFloat(n),
                               width: rozmiary[n].width, height: 25)
            let napis = Napis(linia, w: ramka)
            if let k = Kreska(napis.sciezka, na: ekranie, slad: .napis(napis), atrament: g.atrament, znak: i) { gotowe[i].kreski.append(k) }
        }
    }
    return gotowe.flatMap(\.kreski)
}


// ---------- spojrzenie ----------

// Ten sam rysunek w notchu i na przezroczystym płótnie. Ścięte od góry
// tęczówki i szczelina między nimi tworzą pyszczek nawet w pasku menu.
struct Oczy {
    var wzrok = CGPoint.zero
    var otwarcie: CGFloat = 1
    var pytanie: CGFloat = 0
    var zrenica: CGFloat = 1                             // rozszerza się, gdy Sowa coś połyka albo zapamiętuje
    var dziob: CGFloat = 0
    var powieki: (lewa: CGFloat, prawa: CGFloat) = (0, 0) // 1 = śpi: z oka zostaje jasny rąbek przy dolnej powiece

    func narysuj(w c: CGContext) {
        c.saveGState()
        defer { c.restoreGState() }
        c.scaleBy(x: 1, y: max(0.10, otwarcie))
        for strona: CGFloat in [-1, 1] {
            c.saveGState()
            c.translateBy(x: 6.35 * strona, y: 0)
            oko(w: c, strona: strona, powieka: min(1, max(0, strona < 0 ? powieki.lewa : powieki.prawa)))
            c.restoreGState()
        }
        Self.dziob(w: c, otwarty: dziob)
    }

    // Sowa ma dziób od zawsze. Gdy rozmawia na głos, otwiera go w rytm własnych słów: dolna szczęka schodzi zza górnej.
    static func dziob(w c: CGContext, otwarty u: CGFloat) {
        if u > 0.02 {
            let g = 2.7 * u, bok = 1.35 + 0.5 * u
            c.move(to: CGPoint(x: -1.4, y: 5))
            c.addLine(to: CGPoint(x: 1.4, y: 5))
            c.addLine(to: CGPoint(x: bok, y: 5.2 + g))
            c.addLine(to: CGPoint(x: 0, y: 7.2 + g))
            c.addLine(to: CGPoint(x: -bok, y: 5.2 + g))
            c.closePath()
            c.setFillColor(red: 0.36, green: 0.09, blue: 0.08, alpha: 1)
            c.fillPath()
            c.move(to: CGPoint(x: -bok, y: 4.9 + g))
            c.addQuadCurve(to: CGPoint(x: bok, y: 4.9 + g), control: CGPoint(x: 0, y: 7.1 + g))
            c.addLine(to: CGPoint(x: 0, y: 7.7 + g))
            c.closePath()
            c.setFillColor(red: 0.95, green: 0.62, blue: 0.22, alpha: 1)
            c.fillPath()
        }
        c.move(to: CGPoint(x: -1.95, y: 4.2))
        c.addQuadCurve(to: CGPoint(x: 1.95, y: 4.2), control: CGPoint(x: 0, y: 2.5))
        c.addLine(to: CGPoint(x: 0, y: 7.7))
        c.closePath()
        c.setFillColor(red: 1, green: 0.73, blue: 0.31, alpha: 1)
        c.fillPath()
    }

    // Jedno oko wokół swojego środka: w notchu są dwa, w przycisku kamery jedno.
    func oko(w c: CGContext, strona: CGFloat, powieka: CGFloat) {
            c.saveGState()
            defer { c.restoreGState() }
            c.scaleBy(x: strona, y: 1)
            c.move(to: CGPoint(x: -5.7, y: -2.7))
            c.addCurve(to: CGPoint(x: 5.65, y: -5.7),
                       control1: CGPoint(x: -2.6, y: -5.2), control2: CGPoint(x: 2, y: -5.7))
            c.addCurve(to: CGPoint(x: 0, y: 5.8),
                       control1: CGPoint(x: 6.6, y: 1.2), control2: CGPoint(x: 4.65, y: 5.8))
            c.addCurve(to: CGPoint(x: -5.7, y: -2.7),
                       control1: CGPoint(x: -4.1, y: 5.8), control2: CGPoint(x: -6.2, y: 2.5))
            c.closePath()
            if powieka > 0, let oko = c.path {
                // Skóra powieki ledwo odcina się od czerni, więc zamknięte oko dalej ma swój kształt.
                c.setFillColor(red: 1, green: 0.976, blue: 0.91, alpha: 0.09 * min(1, powieka * 2))
                c.fillPath()
                // Powieka schodzi prosto, a na dole wygina się równo z brzegiem oka.
                let brzeg = miedzy(-7.5, 0.2, powieka), srodek = miedzy(-7.5, 7.6, powieka * powieka)
                c.move(to: CGPoint(x: -7.5, y: brzeg))
                c.addQuadCurve(to: CGPoint(x: 7.5, y: brzeg), control: CGPoint(x: 0, y: srodek))
                c.addLine(to: CGPoint(x: 7.5, y: 9))
                c.addLine(to: CGPoint(x: -7.5, y: 9))
                c.closePath()
                c.clip()
                c.addPath(oko)
            }
            c.setFillColor(red: 1, green: 0.976 - 0.16 * pytanie, blue: 0.91 - 0.47 * pytanie, alpha: 1)
            c.fillPath()
            let x = -0.5 + wzrok.x * strona * 1.75, y = 0.3 + wzrok.y * 1.5
            c.setFillColor(gray: 0.02, alpha: 1)
            let r = 2.95 * zrenica
            c.fillEllipse(in: CGRect(x: x - r, y: y - r, width: 2 * r, height: 2 * r))
            c.setFillColor(gray: 1, alpha: 1)
            c.fillEllipse(in: CGRect(x: x - strona - 0.7, y: y - 2, width: 1.4, height: 1.4))
    }
}
// Wyspa siada tuż obok brzegu kontrolki. W rogu wybiera wolną stronę,
// a dla celu zajmującego cały ekran zostaje przy najbliższym brzegu.
struct Przystan {
    let srodek: CGPoint
    let kierunek: CGPoint

    init(_ r: CGRect, na ekranie: CGSize, omijaj: CGRect = .null) {
        let w = Sylwetka.polowa.width, h = Sylwetka.polowa.height, luz: CGFloat = 12
        let pole = CGRect(origin: .zero, size: ekranie).insetBy(dx: w + 5, dy: h + 5)
        let miejsca = [
            (CGPoint(x: r.midX, y: r.minY - h - luz), CGPoint(x: 0, y: 1)),
            (CGPoint(x: r.midX, y: r.maxY + h + luz), CGPoint(x: 0, y: -1)),
            (CGPoint(x: r.minX - w - luz, y: r.midY), CGPoint(x: 1, y: 0)),
            (CGPoint(x: r.maxX + w + luz, y: r.midY), CGPoint(x: -1, y: 0))
        ]
        let opcje = miejsca.map { (wGranicach($0.0, pole), $0.1) }
        func wolne(_ p: CGPoint) -> Bool {
            !r.insetBy(dx: -w - luz + 1, dy: -h - luz + 1).contains(p)
        }
        let bezNotcha = opcje.filter { !omijaj.insetBy(dx: -w - 4, dy: -h - 4).contains($0.0) }
        let wybor = bezNotcha.first { wolne($0.0) } ?? opcje.first { wolne($0.0) } ?? bezNotcha.first ?? opcje[0]
        srodek = wybor.0
        kierunek = wybor.1
    }
}

// W locie rozciąga się czarna otoczka. Na końcu zostaje w niej spojrzenie
// i krótki czubek w stronę celu. Przy pisaniu oba oczy zbiegają się w stalówkę.
struct Sylwetka {
    var oczy: CGFloat = 1
    var skorupka: CGFloat = 0
    var uniesienie: CGFloat = 0
    var przechyl: CGFloat = 0
    var wskazanie = CGPoint.zero
    var wzrok = CGPoint.zero

    static let polowa = CGSize(width: 23, height: 15)
    static let pioro = Sylwetka(oczy: 0, skorupka: 1)
    static func przy(_ cel: Przystan) -> Self {
        Self(skorupka: 1, wskazanie: cel.kierunek, wzrok: cel.kierunek)
    }

    func wLocie(do koniec: Self, od a: CGPoint, do b: CGPoint, t: CGFloat) -> Self {
        let uskrzydlenie = sin(.pi * t)
        let dx = (b.x - a.x) / max(1, odleglosc(a, b))
        let dy = (b.y - a.y) / max(1, odleglosc(a, b))
        let start = gladko(t * 3.4), laduj = gladko((t - 0.62) / 0.38)
        let wysokosc = uniesienie * (1 - start) + uskrzydlenie
        let lot = CGPoint(x: dx, y: dy)
        return Self(
            oczy: 1 - (1 - oczy) * (1 - start) - (1 - koniec.oczy) * laduj,
            skorupka: 1 - (1 - skorupka) * (1 - start) - (1 - koniec.skorupka) * laduj,
            uniesienie: wysokosc, przechyl: przechyl * (1 - start) + dx * 0.13 * uskrzydlenie,
            wskazanie: pomiedzy(pomiedzy(wskazanie, .zero, start), koniec.wskazanie, laduj),
            wzrok: pomiedzy(pomiedzy(wzrok, lot, start), koniec.wzrok, laduj))
    }

    func narysuj(w c: CGContext, przy p: CGPoint, pytanie: CGFloat, atrament: Atrament? = nil) {
        c.saveGState()
        defer { c.restoreGState() }
        c.translateBy(x: p.x, y: p.y)
        c.rotate(by: przechyl)
        let w = 4.3 + (Self.polowa.width - 4.3 + 3 * uniesienie) * oczy
        let h = 4.3 + (Self.polowa.height - 4.3 + uniesienie) * oczy
        let pole = CGRect(x: -w, y: -h, width: 2*w, height: 2*h)
        if skorupka > 0 {
            c.saveGState()
            c.setAlpha(skorupka)
            c.setShadow(offset: CGSize(width: 0, height: -(3 + 3 * uniesienie)), blur: 6 + 6 * uniesienie,
                        color: CGColor(gray: 0, alpha: 0.29))
            c.setFillColor(gray: 0.015, alpha: 1)
            c.addPath(CGPath(roundedRect: pole, cornerWidth: h, cornerHeight: h, transform: nil))
            c.fillPath()
            c.restoreGState()
            c.setStrokeColor(gray: 1, alpha: 0.24 * skorupka * oczy)
            c.setLineWidth(0.65)
            c.addPath(CGPath(roundedRect: pole, cornerWidth: h, cornerHeight: h, transform: nil))
            c.strokePath()
        }
        let v = hypot(wskazanie.x, wskazanie.y)
        if v > 0 {
            c.saveGState()
            c.rotate(by: atan2(wskazanie.y, wskazanie.x))
            c.translateBy(x: wskazanie.y == 0 ? w : h, y: 0)
            c.scaleBy(x: v, y: v)
            c.move(to: CGPoint(x: -2, y: -6))
            c.addQuadCurve(to: CGPoint(x: 5.5, y: -1), control: CGPoint(x: 0, y: -4))
            c.addQuadCurve(to: CGPoint(x: 5.5, y: 1), control: CGPoint(x: 7.2, y: 0))
            c.addQuadCurve(to: CGPoint(x: -2, y: 6), control: CGPoint(x: 0, y: 4))
            c.setFillColor(gray: 0.015, alpha: 1)
            c.fillPath()
            c.restoreGState()
        }
        if oczy < 1 {
            // Źrenica nabiera koloru, którym zaraz będzie pisać.
            c.setFillColor(atrament?.kolor(1 - oczy) ?? CGColor(gray: 1, alpha: 1 - oczy))
            c.fillEllipse(in: CGRect(x: -3.5, y: -3.5, width: 7, height: 7))
        }
        if oczy > 0 {
            c.setAlpha(oczy)
            c.scaleBy(x: oczy, y: oczy)
            Oczy(wzrok: wzrok, pytanie: pytanie).narysuj(w: c)
        }
    }

    // Źrenica niesie ten sam biały punkt od mikrofonu po koniec kreski.
}

func gladko(_ wartosc: CGFloat) -> CGFloat {
    let t = min(1, max(0, wartosc))
    return t * t * (3 - 2 * t)
}

// ---------- ruch ----------

// Jeden przedział widocznej kreski służy do pisania i ścierania. Pierwszy koniec
// rusza przy zmazywaniu, drugi przy pisaniu. Całkowita część położenia to numer znaku.
struct Kadr {
    var znaki: [Kreska] = []
    var od: CGFloat = 0
    var doKonca: CGFloat = 0
    var zrenica: CGPoint?
    var sylwetka = Sylwetka()
    var atrament: Atrament?

    var pusty: Bool { zrenica == nil && od >= doKonca }

    func narysuj(w c: CGContext, pytanie: CGFloat = 0) {
        c.saveGState()
        defer { c.restoreGState() }
        let obszar = c.boundingBoxOfClipPath
        var i = 0
        while i < znaki.count {
            // Kreski jednego znaku mają wspólny kontur: grot wyrasta z trzonu, a ramiona iksa nie przecinają się ciemną linią.
            let koniec = znaki[i...].firstIndex { $0.znak != znaki[i].znak } ?? znaki.count
            var markery = [(punkty: [CGPoint], szer: [CGFloat])]()
            for j in i..<koniec where obszar.intersects(znaki[j].obszar) {
                let a = max(0, od - CGFloat(j)), b = min(1, doKonca - CGFloat(j)), k = znaki[j]
                guard b > a else { continue }
                switch k.slad {
                case .marker: markery.append(k.wycinek(od: a, doKonca: b))
                case .zakreslacz(let h):
                    c.setFillColor(k.atrament.kolor(k.atrament == .bialy ? 0.30 : 0.40))
                    c.addPath(pas(k.wycinek(od: a, doKonca: b).punkty, wysokosc: h))
                    c.fillPath()
                case .napis(let napis): napis.narysuj(w: c, atrament: k.atrament, od: a, doKonca: b)
                case .numer(let n): numer(n, k, w: c, od: a, doKonca: b)
                }
            }
            if !markery.isEmpty {
                c.saveGState()
                c.setShadow(offset: CGSize(width: 0, height: -1), blur: 4, color: CGColor(gray: 0, alpha: 0.36))
                c.beginTransparencyLayer(auxiliaryInfo: nil)
                c.setFillColor(znaki[i].atrament.kontur)
                for m in markery { c.addPath(wstega(m.punkty, m.szer, dodatek: Kreska.kontur, w: obszar)); c.fillPath() }
                c.endTransparencyLayer()
                c.restoreGState()
                c.setFillColor(znaki[i].atrament.kolor())
                for m in markery { c.addPath(wstega(m.punkty, m.szer, w: obszar)); c.fillPath() }
            }
            i = koniec
        }
        if let p = zrenica { sylwetka.narysuj(w: c, przy: p, pytanie: pytanie, atrament: atrament) }
    }

    // Numer odbija się jak pieczątka: rośnie trochę ponad miarę i siada.
    private func numer(_ n: Int, _ k: Kreska, w c: CGContext, od: CGFloat, doKonca: CGFloat) {
        let srodek = CGPoint(x: (k.obszar.minX + k.obszar.maxX) / 2, y: (k.obszar.minY + k.obszar.maxY) / 2)
        let skala = (gladko(doKonca * 1.3) + 0.22 * sin(.pi * min(1, doKonca)) * doKonca) * (1 - gladko(od))
        guard skala > 0.02 else { return }
        c.saveGState()
        defer { c.restoreGState() }
        c.translateBy(x: srodek.x, y: srodek.y)
        c.scaleBy(x: skala, y: skala)
        let r = Kreska.kolkoNumeru
        c.saveGState()
        c.setShadow(offset: CGSize(width: 0, height: -1.5), blur: 5, color: CGColor(gray: 0, alpha: 0.42))
        c.setFillColor(k.atrament.kontur)
        c.fillEllipse(in: CGRect(x: -r - 1.3, y: -r - 1.3, width: 2 * r + 2.6, height: 2 * r + 2.6))
        c.restoreGState()
        c.setFillColor(k.atrament.kolor())
        c.fillEllipse(in: CGRect(x: -r, y: -r, width: 2 * r, height: 2 * r))
        let linia = Napis.linia("\(n)", kroj: Napis.krojCyfr, stopien: 17), w = CGFloat(CTLineGetTypographicBounds(linia, nil, nil, nil))
        litery(linia, w: c, x: -w / 2, y: 6.2, kolor: k.atrament.jasny ? CGColor(gray: 0.08, alpha: 1) : CGColor(gray: 1, alpha: 1))
    }
}

// Kiedy pióro leci, a kiedy pisze. Długa kreska trwa dłużej niż krótka, a do następnej rzeczy obok
// pióro ma bliżej niż przez cały ekran, więc sześć znaków powstaje tak samo płynnie jak jeden.
struct Rozklad {
    var loty = [Double](), czasy = [Double](), starty = [Double]()
    var koniec = 0.0

    init(_ znaki: [Kreska] = [], od start: CGPoint = .zero) {
        var skad = start
        for (i, k) in znaki.enumerated() {
            let d = Double(odleglosc(skad, k.punkty[0]))
            loty.append(i == 0 ? 0.22 : k.pilnie ? 0.05 : min(0.22, 0.08 + d * 0.00025))
            czasy.append(k.czas)
            starty.append(koniec)
            koniec += loty[i] + czasy[i]
            skad = k.punkty.last!
        }
    }

    // Który znak i jaka jego część. Ujemna część to lot do niego, od -1 do 0.
    func miejsce(_ czas: Double) -> (znak: Int, czesc: CGFloat) {
        guard czas < koniec, let i = starty.lastIndex(where: { $0 <= czas }) else { return (loty.count, 0) }
        let dt = czas - starty[i]
        if dt < loty[i] { return (i, CGFloat(dt / loty[i]) - 1) }
        let t = CGFloat((dt - loty[i]) / czasy[i])
        // Ręka rusza i hamuje łagodnie, ale w środku nie zwalnia.
        return (i, min(1, 0.4 * t + 0.6 * gladko(t)))
    }
}

// Przy rozwiniętej wyspie startujemy przez jej lewe ramię. Łączymy
// krzywe stycznie pod tekstem. Pomiędzy kontrolkami zostaje jeden łuk.
func obokTekstu(_ a: CGPoint, _ b: CGPoint, _ t: CGFloat, pas: CGRect) -> CGPoint {
    func krzywa(_ a: CGPoint, _ c: CGPoint, _ d: CGPoint, _ b: CGPoint, _ u: CGFloat) -> CGPoint {
        let s = pomiedzy(c, d, u)
        return pomiedzy(pomiedzy(pomiedzy(a, c, u), s, u), pomiedzy(s, pomiedzy(d, b, u), u), u)
    }
    let x = max(28, pas.minX - 40)
    let start = CGPoint(x: x, y: a.y)
    let zakret = CGPoint(x: x, y: pas.maxY + 28)
    if b.x <= x + 24 {
        return krzywa(a, start, pomiedzy(zakret, b, 0.4), b, t)
    }
    let pod = CGPoint(x: x + 36, y: zakret.y)
    let d = odleglosc(pod, b)
    let podzial = min(0.7, (zakret.y + 70) / (zakret.y + 70 + d))
    if t < podzial {
        return krzywa(a, start, CGPoint(x: x - 12, y: pod.y), pod, t / podzial)
    }
    let wyjscie = CGPoint(x: pod.x + 48 * (1 - podzial) / podzial, y: pod.y)
    let koniec = CGPoint(x: b.x, y: max(pod.y, b.y - d * 0.18))
    return krzywa(pod, wyjscie, koniec, b, (t - podzial) / (1 - podzial))
}

func lot(_ a: CGPoint, _ b: CGPoint, _ postep: CGFloat, na ekranie: CGSize, pas: CGRect = .null) -> CGPoint {
    let t = gladko(postep)
    if !pas.isNull && pas.height > 50 {
        if a.y < 30 && pas.contains(a) && !pas.contains(b) { return obokTekstu(a, b, t, pas: pas) }
        if b.y < 30 && pas.contains(b) && !pas.contains(a) { return obokTekstu(b, a, 1 - t, pas: pas) }
    }
    let p = pomiedzy(a, b, t)
    let ugiecie = 4 * t * (1 - t) * min(0.09, 58 / max(1, odleglosc(a, b)))
    let strona: CGFloat = a.x < b.x ? 1 : -1
    let luk = CGPoint(x: p.x - strona * (b.y - a.y) * ugiecie,
                      y: p.y + abs(b.x - a.x) * ugiecie)
    return wGranicach(luk, CGRect(origin: .zero, size: ekranie).insetBy(dx: 4.5, dy: 4.5))
}

struct Pioro {
    enum Ruch {
        case stoi
        case pisze(CGPoint)
        case celuje(CGPoint, Przystan, Double)
        case wraca(CGPoint)
    }

    // Oko jest myszką Sowy: stuka dziobkiem w to, co klika, i czeka tam na następny krok. Wraca z odpowiedzią albo gdy długo nic się nie dzieje.
    private let przelot = 0.22, powrot = 0.25, scieranie = 0.24, stuk = 0.16, postoj = 2.0, poKliku = 0.32
    private var ruch = Ruch.stoi
    private var poczatek = 0.0
    private var trwa = 6.0
    private var naStarcie = Sylwetka()
    private var wskazany: CGRect?
    private var przystan: Przystan?
    private var stuka = false
    private var przybycie = 0.0
    private var pas = CGRect.null
    private var odlot: Double?
    private(set) var zmazOd: Double?
    private(set) var kadr = Kadr()
    private(set) var rozklad = Rozklad()

    var pobudka: Double? { [odlot, zmazOd].compactMap { $0 }.min() }

    func wRuchu(_ teraz: Double) -> Bool {
        if case .stoi = ruch { return teraz >= (pobudka ?? .infinity) }
        return true
    }

    mutating func przyjmij(_ w: [String: Any], teraz: Double, dom: CGPoint, ekran: CGSize,
                           omijaj: CGRect = .null) {
        let start = kadr.zrenica ?? dom
        let postac = kadr.zrenica == nil ? Sylwetka() : kadr.sylwetka
        let t = w["t"] as? String
        if case .stoi = ruch { pas = omijaj }
        switch t {
        case "rysuj":
            // Pod notchem zaraz rozwinie się odpowiedź, więc podpis nie może tam usiąść.
            let naOdpowiedz = CGRect(x: ekran.width / 2 - 245, y: 0, width: 490, height: 116)
            let znaki = kreski(w["znaki"], na: ekran, gestosc: Gestosc(w["gestosc"]), omijaj: omijaj.union(naOdpowiedz))
            guard !znaki.isEmpty else { zmaz(teraz); return }
            kadr = Kadr(znaki: znaki, zrenica: start, sylwetka: postac)
            kadr.atrament = znaki[0].atrament
            rozklad = Rozklad(znaki, od: start)
            let czas = Double(liczba(w["trwa"]) ?? 6)
            trwa = czas >= 0 ? czas : 6
            zmazOd = nil
            wskazany = nil
            odlot = nil
            ruch = .pisze(start)
        case "celuje", "dziala", "pyta":
            let r: CGRect
            if t == "celuje" {
                if let ramkaCelu = ramka(w, na: ekran) {
                    r = ramkaCelu
                } else {
                    // Wycofane przewidywanie wraca natychmiast. Po faktycznej
                    // akcji dajemy oku dokończyć lot, nawet gdy klik był szybszy.
                    if ["x", "y", "w", "h"].allSatisfy({ w[$0] == nil }), odlot == nil { wroc(teraz) }
                    return
                }
            } else {
                guard let pt = w["punkt"] as? [Any], pt.count == 2,
                      let x = liczba(pt[0]), let y = liczba(pt[1]),
                      CGRect(origin: .zero, size: ekran).contains(CGPoint(x: x, y: y)) else {
                    if wskazany != nil && odlot == nil { wroc(teraz) }
                    return
                }
                // Gdy cel był przewidziany, mamy już dokładną ramkę z dostępności.
                // Zwykła akcja niesie tylko punkt i dziobek staje tuż przy nim.
                if let cel = wskazany, cel.insetBy(dx: -1, dy: -1).contains(CGPoint(x: x, y: y)) {
                    stuka = t == "dziala"
                    if case .celuje(_, _, let czas) = ruch, poczatek + czas > teraz { przybycie = poczatek + czas }
                    else {
                        przybycie = teraz
                        if stuka, let p = przystan { ruch = .celuje(p.srodek, p, 0); poczatek = teraz } // już tu stoi: stuka od razu
                    }
                    odlot = stuka ? przybycie + postoj : nil
                    return
                }
                r = CGRect(x: x - 3, y: y - 3, width: 6, height: 6)
                    .intersection(CGRect(origin: .zero, size: ekran))
            }
            let cel = Przystan(r, na: ekran, omijaj: omijaj)
            let czas = min(0.43, 0.19 + odleglosc(start, cel.srodek) * 0.00023)
            ruch = .celuje(start, cel, czas)
            wskazany = r
            przystan = cel
            stuka = t == "dziala"
            przybycie = teraz + czas
            odlot = stuka ? przybycie + postoj : nil
            if zmazOd == nil && !kadr.znaki.isEmpty { zmazOd = teraz + trwa }
        case "odpowiedz", "spoczynek":
            // Praca skończona. Ostatni klik ma się jeszcze dać zobaczyć.
            if let o = odlot { odlot = min(o, max(teraz, przybycie + poKliku)) } else if wskazany != nil { wroc(teraz) }
            return
        case "zmaz", "przerwane", "slyszy":
            zmaz(teraz)
            return
        default: return
        }
        pas = omijaj
        naStarcie = postac
        poczatek = teraz
    }

    private mutating func wroc(_ teraz: Double) {
        wskazany = nil
        przystan = nil
        stuka = false
        odlot = nil
        if case .wraca = ruch { return }
        naStarcie = kadr.sylwetka
        if let p = kadr.zrenica { ruch = .wraca(p) }
        else { ruch = .stoi }
        poczatek = teraz
    }

    private mutating func zmaz(_ teraz: Double) {
        zmazOd = min(zmazOd ?? teraz, teraz)
        wroc(teraz)
    }

    // Kolejna komenda zabiera wyspę dokładnie stamtąd, gdzie była widoczna.
    // Czas bezwzględny pozwala ominąć spóźnioną klatkę bez przesuwania gestów.
    mutating func ustaw(_ teraz: Double, dom: CGPoint, ekran: CGSize, spokojnie: Bool) {
        let czas = max(0, teraz - poczatek)
        switch ruch {
        case .pisze(let start):
            let ile = kadr.znaki.count
            let (i, t) = spokojnie ? (ile, 0) : rozklad.miejsce(czas)
            if i < ile {
                let znak = kadr.znaki[i]
                kadr.atrament = znak.atrament
                kadr.doKonca = CGFloat(i) + max(0, t)
                if t < 0 {
                    let a = i == 0 ? start : kadr.znaki[i - 1].punkty.last!
                    let b = znak.punkty[0], u = 1 + t
                    kadr.zrenica = lot(a, b, u, na: ekran, pas: i == 0 ? pas : .null)
                    kadr.sylwetka = (i == 0 ? naStarcie : .pioro).wLocie(do: .pioro, od: a, do: b, t: u)
                } else {
                    kadr.zrenica = znak.miejsce(t).punkt
                    kadr.sylwetka = .pioro
                }
            } else {
                kadr.doKonca = CGFloat(ile)
                poczatek = spokojnie ? teraz : poczatek + rozklad.koniec
                zmazOd = poczatek + trwa
                naStarcie = .pioro
                ruch = .wraca(kadr.znaki[ile - 1].punkty.last!)
            }
        case .celuje(let start, let cel, let dlugosc):
            if spokojnie || czas >= dlugosc {
                let t = (czas - dlugosc) / stuk, wStuku = stuka && !spokojnie && t < 1
                let w = wStuku ? 5 * sin(.pi * CGFloat(t)) : 0
                kadr.zrenica = CGPoint(x: cel.srodek.x + cel.kierunek.x * w, y: cel.srodek.y + cel.kierunek.y * w)
                kadr.sylwetka = .przy(cel)
                if !wStuku { stuka = false; ruch = .stoi }
            } else {
                let t = czas / dlugosc
                kadr.zrenica = lot(start, cel.srodek, t, na: ekran, pas: pas)
                kadr.sylwetka = naStarcie.wLocie(do: .przy(cel), od: start, do: cel.srodek, t: t)
            }
        case .wraca, .stoi: break
        }

        if let kiedy = odlot, teraz >= kiedy {
            wroc(kiedy)
        }
        if case .wraca(let start) = ruch {
            let t = max(0, (teraz - poczatek) / powrot)
            if spokojnie || t >= 1 {
                kadr.zrenica = nil
                ruch = .stoi
            } else {
                kadr.zrenica = lot(start, dom, t, na: ekran, pas: pas)
                kadr.sylwetka = naStarcie.wLocie(do: Sylwetka(), od: start, do: dom, t: t)
            }
        }
        if let od = zmazOd, teraz >= od {
            let t = (teraz - od) / scieranie
            if spokojnie || t >= 1 || kadr.doKonca == 0 {
                kadr.znaki = []
                kadr.od = 0
                kadr.doKonca = 0
                zmazOd = nil
            } else {
                kadr.od = kadr.doKonca * t
            }
        }
    }
}


// ---------- bez okien ----------

// Podgląd ma te same współrzędne i tę samą kreskę co ekran. Jeden piksel
// wejściowego PNG odpowiada punktowi, niezależnie od monitora i jego skali.
// Skala 2 udaje Retinę: tło ma wtedy dwa piksele na punkt.
func obraz(_ plik: String, tlo: String, json: String, skala: CGFloat = 1) throws {
    let url = URL(fileURLWithPath: tlo) as CFURL
    guard let zrodlo = CGImageSourceCreateWithURL(url, nil),
          let podklad = CGImageSourceCreateImageAtIndex(zrodlo, 0, nil) else {
        throw Blad("Nie można odczytać obrazu tła.")
    }
    let rozmiar = CGSize(width: CGFloat(podklad.width) / skala, height: CGFloat(podklad.height) / skala)
    guard let dane = try? JSONSerialization.jsonObject(with: Data(json.utf8)) else {
        throw Blad("Niepoprawny JSON znaków.")
    }
    let lista = (dane as? [String: Any])?["znaki"] ?? dane
    let znaki = kreski(lista, na: rozmiar, gestosc: Gestosc((dane as? [String: Any])?["gestosc"]),
                       omijaj: CGRect(x: rozmiar.width / 2 - 245, y: 0, width: 490, height: 116))
    guard !znaki.isEmpty else { throw Blad("Brak poprawnych znaków do narysowania.") }
    guard let c = CGContext(data: nil, width: podklad.width, height: podklad.height,
                            bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else {
        throw Blad("Nie można przygotować obrazu.")
    }
    c.draw(podklad, in: CGRect(x: 0, y: 0, width: podklad.width, height: podklad.height))
    c.translateBy(x: 0, y: CGFloat(podklad.height))
    c.scaleBy(x: skala, y: -skala)
    Kadr(znaki: znaki, doKonca: CGFloat(znaki.count)).narysuj(w: c)

    let png = NSMutableData()
    guard let wynik = c.makeImage(),
          let cel = CGImageDestinationCreateWithData(png, "public.png" as CFString, 1, nil) else {
        throw Blad("Nie można utworzyć PNG.")
    }
    CGImageDestinationAddImage(cel, wynik, nil)
    guard CGImageDestinationFinalize(cel) else { throw Blad("Nie można zakodować PNG.") }
    do { try (png as Data).write(to: URL(fileURLWithPath: plik), options: .atomic) }
    catch { throw Blad("Nie można zapisać obrazu w pliku \(plik).") }
}


// Klatki całej sceny bez okna: ta sama wyspa i to samo pióro, tylko czas podstawiony.
// scena: [{"po":0.0,"t":"slyszy","tekst":...}, ...], klatki co 1/fps sekundy do pliku k0001.png itd. Oprócz wiadomości Sowy scena zna mysz:
// {"t":"mysz","x":-200,"y":40} (od środka górnej krawędzi), {"t":"nacisnij"}, {"t":"pusc"}, {"t":"niesie","v":true}, {"t":"upusc","plik":"..."}.
@MainActor
func film(_ katalog: String, json: String, doKonca: Double, fps: Double, ekran: CGSize) throws -> Double {
    guard let scena = try? JSONSerialization.jsonObject(with: Data(json.utf8)) as? [[String: Any]] else { throw Blad("Niepoprawny JSON sceny.") }
    let t0 = 1000.0, d = Dziupla(notch: CGSize(width: 190, height: 32)), srodek = ekran.width / 2, szer = Int(ekran.width) * 2, wys = Int(ekran.height) * 2
    let bezCienia = ProcessInfo.processInfo.environment["BEZ_CIENIA"] != nil
    var pioro = Pioro(), zostalo = scena[...], rysowanie = 0.0
    d.guzik = { co in
        switch co { case .mikrofon: d.mikrofon.kliknij(); case .kamera: d.kamera.kliknij(); case .rozmowa: d.rozmowa.kliknij() }
    }
    var widacKursor = false
    d.krok(do: t0)
    var dom: CGPoint { d.widacOczy ? CGPoint(x: srodek + d.ox.x, y: d.oy.x) : CGPoint(x: srodek, y: 28) }
    for n in 0...Int(doKonca * fps) {
        let teraz = t0 + Double(n) / fps
        while let m = zostalo.first, t0 + (m["po"] as? Double ?? 0) <= teraz {
            zostalo = zostalo.dropFirst()
            let przed = dom, t = m["t"] as? String ?? ""
            switch t {
            case "mysz": d.rusz(CGFloat(m["x"] as? Double ?? 0), CGFloat(m["y"] as? Double ?? 0))
            case "nacisnij": d.wcisnij()
            case "pusc": d.pusc()
            case "kursor": widacKursor = m["widac"] as? Bool ?? true
            case "niesie": d.wlecze = m["v"] as? Bool ?? true; if let q = m["plik"] as? String { Ikona.zBoku(q) }
            case "upusc": d.upusc(Ikona.pliku(m["plik"] as? String ?? ""))
            default: if !["rysuj", "celuje", "zmaz"].contains(t) { d.przyjmij(m) }
            }
            if ["rysuj", "celuje", "zmaz", "przerwane", "slyszy", "dziala", "pyta", "odpowiedz", "spoczynek"].contains(t) {
                pioro.przyjmij(m, teraz: teraz, dom: przed, ekran: ekran, omijaj: CGRect(x: srodek - d.W.cel / 2, y: 0, width: d.W.cel, height: 110))
            }
        }
        d.krok(do: teraz)
        pioro.ustaw(teraz, dom: dom, ekran: ekran, spokojnie: false)
        d.pozaWyspa = pioro.kadr.zrenica != nil
        guard let c = CGContext(data: nil, width: szer, height: wys, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue),
              let tlo = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: [CGColor(red: 0.55, green: 0.66, blue: 0.78, alpha: 1), CGColor(red: 0.86, green: 0.82, blue: 0.78, alpha: 1)] as CFArray, locations: nil)
        else { throw Blad("Nie można narysować klatki.") }
        c.translateBy(x: 0, y: CGFloat(wys)); c.scaleBy(x: 2, y: -2)
        c.drawLinearGradient(tlo, start: .zero, end: CGPoint(x: 0, y: ekran.height), options: [])
        let start = ProcessInfo.processInfo.systemUptime
        c.saveGState(); c.translateBy(x: srodek, y: 0); d.rysuj(c, cien: !bezCienia); c.restoreGState()
        rysowanie += ProcessInfo.processInfo.systemUptime - start
        pioro.kadr.narysuj(w: c, pytanie: d.faza == .pyta ? 1 : 0)
        if widacKursor { // na filmie nie ma myszy, więc bez strzałki suwaki ruszałyby się same
            c.saveGState(); c.translateBy(x: srodek + d.mysz.x, y: d.mysz.y)
            c.addLines(between: [(0, 0), (0, 16.5), (3.9, 12.9), (6.5, 18.6), (8.9, 17.5), (6.4, 12), (11.6, 11.7)].map { CGPoint(x: $0.0, y: $0.1) }); c.closePath()
            c.setFillColor(.black); c.setStrokeColor(.white); c.setLineWidth(1.3); c.setLineJoin(.round); c.drawPath(using: .fillStroke); c.restoreGState()
        }
        let url = URL(fileURLWithPath: katalog).appendingPathComponent(String(format: "k%04d.png", n))
        guard let gotowy = c.makeImage(), let cel = CGImageDestinationCreateWithURL(url as CFURL, "public.png" as CFString, 1, nil) else { throw Blad("Nie można zapisać klatki.") }
        CGImageDestinationAddImage(cel, gotowy, nil)
        guard CGImageDestinationFinalize(cel) else { throw Blad("Nie można zapisać klatki.") }
    }
    return rysowanie / (doKonca * fps + 1)
}

// Nazwy i opisy w ustawieniach, które w tym języku nie mieszczą się na swoim miejscu.
@MainActor
private func ciasno(_ d: Dziupla) -> [String] {
    var w = d.przelaczniki.indices.filter { Dziupla.przelW($0) - szer(d.przelaczniki[$0].nazwa, 14) <= 44 }.map { d.przelaczniki[$0].nazwa }
    w += d.jezyki.map(\.nazwa).filter { szer($0, 14) + 25 + 24 > Dziupla.jezykW }
    let tor = Dziupla.tor, r = tor.height / 2
    for s in d.suwaki {
        if -243 + szer(s.nazwa, 14.5) > tor.minX - 10 { w.append(s.nazwa) }
        let miejsca = (0..<(s.stopni ?? 41)).map { CGFloat($0) / CGFloat((s.stopni ?? 41) - 1) }
        for v in miejsca where v > 0.60 ? Dziupla.suwX(v) - r - 7 - szer(s.opis(v), 13.5) < tor.minX + 10 : Dziupla.suwX(v) + r + 11 + szer(s.opis(v), 13.5) > tor.maxX - 14 { w.append("\(s.nazwa): \(s.opis(v))") }
    }
    return w
}

// Zna wszystkie wiadomości Sowy i trzy własne: {"t":"nacisnij","id":"tak"} klika to, co pod tą nazwą zna czytnik ekranu, tak jak kliknąłby człowiek,
// {"t":"przestaw","id":"sluch","v":0.5} ustawia suwak, a na {"t":"co_widac"} przychodzi {"t":"widac",...}. Prawdziwy notch tych trzech nie słucha.
@MainActor
func bezOkna() {
    let d = Dziupla(notch: CGSize(width: 190, height: 32))
    let teraz = { ProcessInfo.processInfo.systemUptime }
    d.wyslij = { w in
        guard let dane = try? JSONSerialization.data(withJSONObject: w, options: [.withoutEscapingSlashes]) else { return }
        FileHandle.standardOutput.write(dane + Data("\n".utf8))
    }
    d.guzik = { co in
        switch co {
        case .mikrofon: d.mikrofon.kliknij(); d.wyslij(["t": "mikrofon", "wyciszony": !d.mikrofon.wl, "nr": d.mikrofon.nr])
        case .kamera: d.kamera.kliknij(); d.wyslij(["t": "kamera", "patrzy": d.kamera.wl, "nr": d.kamera.nr])
        case .rozmowa: d.rozmowa.kliknij(); d.wyslij(["t": "rozmowa", "trwa": d.rozmowa.wl, "nr": d.rozmowa.nr])
        }
    }
    func przyjmij(_ w: [String: Any]) {
        d.krok(do: teraz())
        let id = w["id"] as? String ?? ""
        switch w["t"] as? String {
        case "nacisnij":
            if let k: Rzecz = ["tak": .tak, "mikrofon": .guz(0), "kamera": .guz(1), "rozmowa": .guz(2)][id] { d.klik(k) } else if let k = d.dlaCzytnika.first(where: { $0.id == id })?.nacisnij { d.klik(k) } else { d.wyslij(["t": "nie_ma", "id": id]) }
        case "przestaw":
            guard let i = d.suwaki.firstIndex(where: { $0.klucz == id }), let v = w["v"] as? Double else { return }
            d.wyslij(["t": "ustaw", "co": id, "v": v]); d.suwaki[i].v.cel = CGFloat(v)
        case "co_widac":
            d.wyslij(["t": "widac", "faza": d.naWierzchu.map { "\($0)" } ?? "", "id": d.dlaCzytnika.map(\.id), "napisy": d.dlaCzytnika.map(\.nazwa), "zywe": d.zywe.count, "ciasno": ciasno(d), "jezyk": d.jezyki.filter(\.wl).map(\.klucz), "ustawienia": Dictionary(uniqueKeysWithValues: d.suwaki.map { ($0.klucz, Double($0.v.cel)) })])
        case "rysuj", "celuje", "zmaz", "koniec": break
        default: d.przyjmij(w)
        }
    }
    Timer.scheduledTimer(withTimeInterval: 1.0 / 60, repeats: true) { _ in MainActor.assumeIsolated { d.krok(do: teraz()) } }
    Thread.detachNewThread {
        while let linia = readLine(strippingNewline: true) {
            guard let w = try? JSONSerialization.jsonObject(with: Data(linia.utf8)) as? [String: Any] else { continue }
            DispatchQueue.main.async { MainActor.assumeIsolated { przyjmij(w) } }
        }
        exit(0)
    }
}

struct Blad: LocalizedError {
    let errorDescription: String?
    init(_ opis: String) { errorDescription = opis }
}
// ---------- sprawdzian ----------

@MainActor
func sprawdz() throws {
    var licznik = 0
    func wymagaj(_ warunek: Bool, _ opis: String) throws {
        guard warunek else { throw Blad(opis) }
        licznik += 1
    }
    let ekran = CGSize(width: 800, height: 600)
    let dom = CGPoint(x: 400, y: 25)
    let dane: [String: Any] = ["rodzaj": "obrys", "x": 100, "y": 200, "w": 80, "h": 24]
    let linia = dane.merging(["rodzaj": "podkreslenie"]) { _, b in b }
    let strzalka = dane.merging(["rodzaj": "strzalka"]) { _, b in b }
    let lista = [dane, linia, strzalka]
    guard let r = ramka(dane, na: ekran) else { throw Blad("Odrzucono poprawną ramkę.") }
    func znak(_ rodzaj: String, _ zmiany: [String: Any] = [:]) -> [String: Any] {
        dane.merging(["rodzaj": rodzaj]) { _, b in b }.merging(zmiany) { _, b in b }
    }
    let znaki = kreski(lista, na: ekran)
    try wymagaj(znaki.map(\.znak) == [0, 1, 2, 2], "Strzałka powinna mieć trzon i grot w jednym znaku.")
    try wymagaj(znaki.map(\.punkty) == kreski(lista, na: ekran).map(\.punkty), "Kreski migoczą.")
    let petla = znaki[0].punkty, kreska = znaki[1].punkty, trzon = znaki[2].punkty, grotStrzalki = znaki[3].punkty
    try wymagaj(petla.allSatisfy { (6.49...15).contains(odleglosc($0, wGranicach($0, r))) }, "Obrys gubi luz wokół ramki.")
    try wymagaj(petla.last!.x > petla[0].x && odleglosc(petla.first!, petla.last!) <= 26, "Końce pętli powinny się lekko minąć.")
    try wymagaj(kreska.first?.x == r.minX && kreska.last?.x == r.maxX &&
                kreska.allSatisfy { $0.y > r.maxY + 2 } && Set(kreska.map(\.y)).count > 1,
                "Podkreślenie powinno biec pod elementem w prawo i lekko falować.")
    let czubek = Podejscie(r, na: ekran).czubek
    try wymagaj(odleglosc(trzon.last!, czubek) < 0.01 && grotStrzalki.contains(trzon.last!) && odleglosc(trzon[0], dom) < odleglosc(czubek, dom) &&
                (trzon + grotStrzalki).allSatisfy { !r.insetBy(dx: -2, dy: -2).contains($0) },
                "Strzałka powinna dochodzić od strony notcha i zatrzymać się tuż przed celem: \(czubek), \(trzon.last!), \(grotStrzalki).")

    // Kółko mieści rzecz w środku i nie rozlewa się na sąsiadów, także przy długim wierszu tekstu.
    for (w, h) in [(24, 24), (80, 24), (420, 20), (60, 300), (300, 220)] as [(CGFloat, CGFloat)] {
        let rzecz = CGRect(x: 200, y: 150, width: w, height: h)
        let owal = kolko(rzecz, faza: 1), pole = obwiednia(owal)
        try wymagaj(owal.allSatisfy { !rzecz.contains($0) } && pole.contains(rzecz), "Kółko przecina rzecz \(w)x\(h).")
        let luzX = rzecz.minX - pole.minX, luzY = rzecz.minY - pole.minY
        try wymagaj(luzX < min(w, h) * 0.6 + 26 && luzY < min(w, h) * 0.6 + 26, "Kółko za duże dla \(w)x\(h): \(luzX), \(luzY).")
    }

    // Obrys po kształcie idzie tuż za krawędzią w obu kierunkach podania punktów.
    let wieza = [[300, 100], [340, 80], [380, 100], [380, 400], [300, 400]]
    for ps in [wieza, wieza.reversed()] {
        let k = kreski([["rodzaj": "ksztalt", "punkty": ps, "kolor": "zielony"]], na: ekran)
        let wielokat = CGMutablePath()
        wielokat.addLines(between: ps.map { CGPoint(x: $0[0], y: $0[1]) })
        wielokat.closeSubpath()
        try wymagaj(k.count == 1 && k[0].atrament == .zielony, "Nie powstał kształt.")
        let wSrodku = k[0].punkty.filter { wielokat.contains($0) }.count
        try wymagaj(wSrodku == 0 && obwiednia(k[0].punkty).insetBy(dx: 12, dy: 12).width <= 80, "Kształt wchodzi na rzecz: \(wSrodku) punktów.")
    }
    let droga = kreski([["rodzaj": "trasa", "punkty": [[100, 100], [200, 180], [300, 160], [420, 300]]]], na: ekran)
    try wymagaj(droga.count == 1 && droga[0].punkty.first == CGPoint(x: 100, y: 100) && droga[0].punkty.last == CGPoint(x: 420, y: 300),
                "Trasa powinna łączyć pierwszy punkt z ostatnim.")

    // Kilka ekranów: rzecz trafia na swój, liczona od jego rogu, a z pozostałych oko schodzi.
    let uklad = [CGRect(x: 0, y: 0, width: 1728, height: 1117), CGRect(x: -1080, y: -400, width: 1080, height: 1920), CGRect(x: 1728, y: 0, width: 1920, height: 1080)]
    func rodzaje(_ r: [(czesci: [[String: Any]], cel: Bool)]) -> [String] { r.map { $0.czesci.map { $0["t"] as? String ?? "" }.joined(separator: "+") + ($0.cel ? "!" : "") } }
    let celuje = rozdziel(["t": "celuje", "x": 1700, "y": 50, "w": 128, "h": 30], na: uklad)
    try wymagaj(rodzaje(celuje) == ["spoczynek", "spoczynek", "celuje!"] && ramka(celuje[2].czesci[0], na: uklad[2].size) == CGRect(x: 0, y: 50, width: 100, height: 30),
                "Cel na drugim ekranie: \(celuje).")
    let dziala = rozdziel(["t": "dziala", "tekst": "Klikam", "x": 0.5, "punkt": [-80, -300]], na: uklad)
    try wymagaj(rodzaje(dziala) == ["spoczynek", "dziala!", "spoczynek"] && dziala[1].czesci[0]["punkt"] as? [CGFloat] == [1000, 100] && liczba(dziala[1].czesci[0]["x"]) == 0.5,
                "Klik na ekranie z ujemnymi współrzędnymi: \(dziala).")
    let naTv: [[String: Any]] = [["rodzaj": "strzalka", "x": 2028, "y": 200, "w": 80, "h": 24, "skad": ["x": 2228, "y": 400, "w": 100, "h": 40]],
                                 ["rodzaj": "trasa", "punkty": [[1828, 100], [1928, 180], [2148, 300]]]]
    let naZero: [[String: Any]] = [["rodzaj": "strzalka", "x": 300, "y": 200, "w": 80, "h": 24, "skad": ["x": 500, "y": 400, "w": 100, "h": 40]],
                                   ["rodzaj": "trasa", "punkty": [[100, 100], [200, 180], [420, 300]]]]
    let rysunek = rozdziel(["t": "rysuj", "znaki": naTv, "trwa": 9], na: uklad)
    try wymagaj(rodzaje(rysunek) == ["spoczynek+zmaz", "spoczynek+zmaz", "rysuj!"] &&
                kreski(rysunek[2].czesci[0]["znaki"], na: uklad[2].size).map(\.punkty) == kreski(naZero, na: uklad[2].size).map(\.punkty), "Rysunek na telewizorze nie jest taki jak na Macu.")
    try wymagaj(rodzaje(rozdziel(["t": "dziala", "tekst": "Piszę"], na: uklad)) == ["dziala", "dziala", "dziala"] && rodzaje(rozdziel(["t": "zmaz"], na: uklad)) == ["zmaz", "zmaz", "zmaz"],
                "Wiadomość bez miejsca należy do wszystkich kartek.")
    try wymagaj(rodzaje(rozdziel(["t": "dziala", "punkt": [9000, 5]], na: uklad)) == ["spoczynek", "spoczynek", "spoczynek"], "Punkt poza ekranami nie jest na żadnym.")
    let jeden = rozdziel(["t": "dziala", "punkt": [5, 5]], na: [uklad[0]])
    try wymagaj(rodzaje(jeden) == ["dziala"] && jeden[0].czesci[0]["punkt"] as? [Int] == [5, 5], "Przy jednym ekranie wiadomość przechodzi bez zmian.")

    let skad = CGRect(x: 500, y: 400, width: 100, height: 40)
    let miedzy = kreski([znak("strzalka", ["skad": ["x": 500, "y": 400, "w": 100, "h": 40]])], na: ekran)
    try wymagaj(miedzy.count == 2 && odleglosc(miedzy[0].punkty[0], wGranicach(miedzy[0].punkty[0], skad)) < 14 &&
                odleglosc(miedzy[0].punkty.last!, wGranicach(miedzy[0].punkty.last!, r)) < 14 &&
                miedzy[0].punkty.allSatisfy { !r.contains($0) && !skad.contains($0) }, "Strzałka nie łączy dwóch rzeczy.")
    try wymagaj(kreski([znak("skreslenie")], na: ekran).count == 1 && kreski([znak("skreslenie", ["h": 200])], na: ekran).count == 2,
                "Wiersz skreśla jedna kreska, duży obraz iks.")
    let numery = kreski([znak("numer"), znak("obrys"), znak("numer", ["y": 300]), znak("numer", ["x": 0, "y": 0])], na: ekran)
        .compactMap { k -> Int? in if case .numer(let n) = k.slad { return n } else { return nil } }
    try wymagaj(numery == [1, 2, 3], "Numery nie idą po kolei: \(numery).")

    // Zakreślacz: jeden wiersz to jeden pas, akapit to wężyk bez dziur przy zawracaniu.
    let wiersz = zakreslenie(r, faza: 0)
    try wymagaj(wiersz.wysokosc > r.height && wiersz.slad.last!.x > r.maxX, "Zakreślacz nie obejmuje wiersza.")
    let akapit = CGRect(x: 100, y: 100, width: 300, height: 96), wezyk = zakreslenie(akapit, faza: 0)
    let plama = pas(wezyk.slad, wysokosc: wezyk.wysokosc)
    var dziury = 0
    for x in stride(from: akapit.minX + 1, to: akapit.maxX, by: 7) {
        for y in stride(from: akapit.minY + 2, to: akapit.maxY - 1, by: 3) where !plama.contains(CGPoint(x: x, y: y)) { dziury += 1 }
    }
    try wymagaj(dziury == 0, "Zakreślony akapit ma dziury: \(dziury).")

    // Marker: grubość się zmienia, ale łagodnie, a wstęga nie ma przerw na pętli ani na grocie.
    for k in znaki {
        try wymagaj(k.szer.max()! - k.szer.min()! > 0.8 && zip(k.szer, k.szer.dropFirst()).allSatisfy { abs($0 - $1) < 0.9 }, "Zła grubość markera.")
        let ksztalt = wstega(k.punkty, k.szer)
        try wymagaj(k.punkty.allSatisfy { ksztalt.contains($0) }, "Marker ma dziury.")
    }

    // Podpis: cały na ekranie, obok swojego znaku, nie na nim, nie na innym i nie pod notchem.
    let duzy = CGSize(width: 1728, height: 1117), odpowiedz = CGRect(x: 619, y: 0, width: 490, height: 116)
    func napisy(_ ks: [Kreska]) -> [CGRect] { ks.compactMap { if case .napis(let n) = $0.slad { return n.tabliczka } else { return nil } } }
    for rodzaj in ["obrys", "kolko", "podkreslenie", "strzalka", "zakreslacz", "numer"] {
        for (x, y) in [(0, 0), (0, 500), (0, 1093), (560, 0), (824, 40), (824, 500), (824, 1093), (1648, 0), (1648, 500), (1648, 1093)] {
            let ks = kreski([znak(rodzaj, ["x": x, "y": y, "podpis": "Panorama Tower"])], na: duzy, omijaj: odpowiedz)
            let rzecz = CGRect(x: x, y: y, width: 80, height: 24), n = napisy(ks)
            try wymagaj(n.count == 1 && CGRect(origin: .zero, size: duzy).contains(n[0]) && !n[0].intersects(rzecz) && !n[0].intersects(odpowiedz),
                        "Podpis źle stoi: \(rodzaj) przy (\(x), \(y)), \(n).")
        }
    }
    let dwa = napisy(kreski([znak("obrys", ["podpis": "stara cena"]), znak("obrys", ["x": 200, "podpis": "nowa cena"])], na: ekran))
    try wymagaj(dwa.count == 2 && !dwa[0].intersects(dwa[1]), "Podpisy nachodzą na siebie.")
    let gesto = (0..<20).map { $0 < 9 ? String(repeating: "9", count: 30) : String(repeating: "0", count: 30) }
    let omija = napisy(kreski([znak("obrys", ["y": 240, "podpis": "Tutaj"])], na: ekran, gestosc: Gestosc(gesto)))
    try wymagaj(omija.count == 1 && omija[0].minY > 264, "Podpis usiadł na tekście: \(omija).")
    try wymagaj(Gestosc(["12", "3"]) == nil && Gestosc(["1a"]) == nil && Gestosc(5) == nil, "Przyjęto zepsutą siatkę.")
    let dlugiPodpis = Napis.wiersze("Najwyższy budynek w całym mieście, otwarty w dwa tysiące osiemnastym roku, osiemdziesiąt pięć pięter")
    try wymagaj(dlugiPodpis.count == 2 && dlugiPodpis[1].hasSuffix("…") && dlugiPodpis.allSatisfy { Napis.rozmiar(Napis.linia($0)).width <= Napis.najszerszy + 1 },
                "Długi podpis: \(dlugiPodpis).")
    try wymagaj(Napis.wiersze("  ").isEmpty && Napis.wiersze("żółć") == ["żółć"], "Zły podział podpisu.")
    try wymagaj(Napis.wiersze("droższy o 2 500 zł").count == 1, "Krótki podpis niepotrzebnie złamany na dwa wiersze.")
    let staraCena: [String: Any] = ["rodzaj": "skreslenie", "x": 300, "y": 304, "w": 60, "h": 16], nowaCena: [String: Any] = ["rodzaj": "kolko", "x": 372, "y": 298, "w": 104, "h": 26]
    let ceny = kreski([staraCena, nowaCena], na: ekran)
    try wymagaj(ceny.count == 2 && ceny[0].punkty.map(\.x).max()! < ceny[1].punkty.map(\.x).min()!, "Kółko wchodzi na skreśloną cenę obok.")

    let margines: CGFloat = 6
    for (x, y) in [(0, 0), (0, 578), (722, 0), (722, 578), (360, 0)] {
        let skraj = ["obrys", "kolko", "podkreslenie", "strzalka", "skreslenie", "numer"].map { znak($0, ["x": x, "y": y]) }
        let przyciete = kreski(skraj, na: ekran)
        try wymagaj(przyciete.count == 7 && przyciete.allSatisfy { znak in
            znak.punkty.allSatisfy { p in
                p.x >= margines && p.y >= margines && p.x <= ekran.width - margines && p.y <= ekran.height - margines
            }
        }, "Zły margines przy (\(x), \(y)).")
    }

    var bledne: [Any] = [NSNull(), [:], ["rodzaj": "obrys"], "znak", ["rodzaj": "ksztalt", "punkty": [[1, 2], [30, 40]]],
                         ["rodzaj": "trasa", "punkty": [[1, 2], ["a", 4], [5]]], ["rodzaj": "trasa"]]
    for klucz in ["x", "y", "w", "h"] {
        bledne.append(dane.filter { $0.key != klucz })
        for zla in [-1, Double.nan, Double.infinity, "5", true] as [Any] {
            bledne.append(dane.merging([klucz: zla]) { _, b in b })
        }
    }
    for zmiana: [String: Any] in [["w": 0], ["h": 0], ["rodzaj": "inny"], ["x": 800], ["y": 600]] {
        bledne.append(dane.merging(zmiana) { _, b in b })
    }
    try wymagaj(kreski([], na: ekran).isEmpty && kreski(bledne, na: ekran).isEmpty,
                "Błędne dane nie zostały odrzucone.")
    try wymagaj(kreski(bledne + lista, na: ekran).count == 4, "Utracono poprawne znaki z mieszanej listy.")
    try wymagaj(kreski([znak("obrys", ["kolor": "różowy"])], na: ekran).first?.atrament == .bursztyn, "Nieznany kolor powinien dać bursztyn.")

    // Podstawiamy czas, by sprawdzić również środek gestu bez uruchamiania pętli AppKit.
    var p = Pioro()
    func wyslij(_ w: [String: Any], _ czas: Double) {
        p.przyjmij(w, teraz: czas, dom: dom, ekran: ekran)
    }
    func kadr(_ czas: Double, spokojnie: Bool = false) -> Kadr {
        p.ustaw(czas, dom: dom, ekran: ekran, spokojnie: spokojnie)
        return p.kadr
    }
    let szesc = (0..<6).map { znak("obrys", ["y": 80 * $0 + 60, "podpis": "Krok \($0)"]) }
    try wymagaj(Rozklad(kreski(szesc, na: ekran), od: dom).koniec < 5.5, "Sześć podpisanych znaków powstaje za wolno.")
    wyslij(["t": "rysuj", "znaki": lista], 0)
    let plan = p.rozklad, wszystkie = plan.koniec
    let lot = kadr(0.11), polowa = kadr(plan.loty[0] + plan.czasy[0] / 2)
    try wymagaj(lot.zrenica != nil && lot.doKonca == 0, "W locie powstała kreska.")
    try wymagaj(abs(polowa.doKonca - 0.5) < 0.001 &&
                polowa.zrenica == znaki[0].wycinek(od: 0, doKonca: polowa.doKonca).punkty.last,
                "Źrenica rozminęła się z końcem kreski.")
    try wymagaj(kadr(plan.starty[1] + 0.01).doKonca == 1 && kadr(wszystkie + 0.01).doKonca == 4, "Zła kolejność znaków.")
    try wymagaj(kadr(wszystkie + 0.3).zrenica == nil && kadr(wszystkie + 5.9).od == 0, "Powrót lub czas trwania są niepoprawne.")
    let scierany = kadr(wszystkie + 6.12)
    try wymagaj(abs(scierany.od - 2) < 0.01 && scierany.doKonca == 4 && kadr(wszystkie + 6.25).pusty,
                "Zmazywanie powinno iść od początku kreski przez 0,24 s.")
    wyslij(dane.merging(["t": "celuje"]) { _, b in b }, 8)
    let czeka = kadr(9)
    try wymagaj(czeka.zrenica != nil && czeka.znaki.isEmpty && !p.wRuchu(9), "Celowanie zostawia ślad.")
    wyslij(["t": "celuje", "x": 44], 9)
    try wymagaj(kadr(9).zrenica == czeka.zrenica && !p.wRuchu(9), "Niepełny cel ruszył pióro.")
    wyslij(["t": "celuje"], 9)
    try wymagaj(kadr(9.26).pusty, "Źrenica nie wróciła z celowania.")
    wyslij(["t": "rysuj", "znaki": lista, "trwa": 1], 10)
    let gotowe = kadr(10, spokojnie: true)
    try wymagaj(gotowe.doKonca == 4 && gotowe.zrenica == nil && kadr(11, spokojnie: true).pusty,
                "Ograniczenie ruchu nie działa.")
    for t in ["zmaz", "przerwane", "slyszy"] {
        wyslij(["t": "rysuj", "znaki": lista], 12)
        _ = kadr(12.4)
        wyslij(["t": t], 12.4)
        try wymagaj(kadr(12.7).pusty && !p.wRuchu(12.7), "Nie przerwano rysowania po \(t).")
    }
    wyslij(["t": "rysuj", "znaki": lista], 13)
    let przed = kadr(13.4)
    wyslij(["t": "rysuj", "znaki": [linia]], 13.4)
    let po = kadr(13.4)
    try wymagaj(po.znaki.count == 1 && po.zrenica == przed.zrenica && po.doKonca == 0,
                "Nowy rysunek nie przejął pióra.")
    wyslij(["t": "rysuj", "znaki": [linia], "trwa": 1], 14)
    _ = kadr(14, spokojnie: true)
    wyslij(dane.merging(["t": "celuje"]) { _, b in b }, 14.5)
    let celowanie = kadr(14.5, spokojnie: true)
    try wymagaj(celowanie.zrenica == czeka.zrenica && celowanie.doKonca == 1,
                "Celowanie bez ruchu nie ustawiło od razu źrenicy.")
    let poZmazaniu = kadr(15.3)
    try wymagaj(poZmazaniu.zrenica == czeka.zrenica && poZmazaniu.znaki.isEmpty && !p.wRuchu(15.3),
                "Wygaśnięcie śladu przerwało celowanie.")
    do {
        let w = Sylwetka.polowa.width, h = Sylwetka.polowa.height
        for x in [0, 360, 720] {
            for y in [0, 264, 576] {
                let r = CGRect(x: x, y: y, width: 80, height: 24)
                let cel = Przystan(r, na: ekran)
                let pole = CGRect(x: cel.srodek.x - w, y: cel.srodek.y - h, width: 2 * w, height: 2 * h)
                try wymagaj(CGRect(origin: .zero, size: ekran).contains(pole) && !pole.intersects(r),
                            "Wyspa zasłania cel albo wypada poza ekran.")
            }
        }
    }

    let pierwszy: [String: Any] = ["t": "dziala", "punkt": [140, 212]]
    p = Pioro()
    wyslij(pierwszy, 36)
    let stoi = kadr(36.7).zrenica!
    try wymagaj(!p.wRuchu(36.7) && kadr(38).zrenica == stoi && kadr(39.2).pusty, "Oko nie czekało przy celu albo nie wróciło po akcji.")
    try wymagaj(odleglosc(stoi, CGPoint(x: 140, y: 212)) < 3 + 12 + Sylwetka.polowa.height + 1, "Dziobek nie staje tuż przy klikanym punkcie.")
    // Następny krok w tym samym miejscu: stuka od razu, bez lotu. Stuknięcie idzie w stronę celu i wraca.
    p = Pioro(); wyslij(pierwszy, 50); _ = kadr(50.8); wyslij(pierwszy, 51)
    let wStuku = kadr(51.08).zrenica!
    try wymagaj(abs(odleglosc(wStuku, stoi) - 5) < 0.1 && odleglosc(wStuku, CGPoint(x: 140, y: 212)) < odleglosc(stoi, CGPoint(x: 140, y: 212)) && kadr(51.2).zrenica == stoi && !p.wRuchu(51.2),
                "Oko nie stuka w cel.")
    // Dalszy krok gdzie indziej: leci stamtąd, gdzie stoi, a nie z notcha.
    wyslij(["t": "dziala", "punkt": [400, 300]], 52)
    try wymagaj(odleglosc(kadr(52.001).zrenica!, stoi) < 3, "Między krokami oko wróciło do notcha.")
    // Odpowiedź odwołuje je od razu, ale ostatni klik da się jeszcze zobaczyć.
    wyslij(["t": "odpowiedz"], 52.1)
    try wymagaj(kadr(52.5).zrenica != nil && kadr(53.2).pusty, "Po odpowiedzi oko nie wróciło do notcha.")
    // Ograniczenie ruchu: staje i nie stuka.
    p = Pioro(); wyslij(pierwszy, 60)
    try wymagaj(kadr(60.01, spokojnie: true).zrenica == stoi && !p.wRuchu(60.02), "Przy ograniczonym ruchu oko stuka.")

    // Oko agenta: mrugnięcia, wiersze i kilka oczu naraz.
    func agent(_ numer: Int = 1, _ zmiany: [String: Any] = [:]) -> [String: Any] {
        ["numer": numer, "nazwa": "Ceny", "etapy": [String](), "etap": 0, "kroki": ["Szukam"], "ile": 1, "stan": "pracuje", "obraz": "", "tekst": ""]
            .merging(zmiany) { _, b in b }
    }
    var o = OkoAgenta(1, 300)
    o.przyjmij(agent(1, ["tekst": "Pierwsza strona"]), 300)
    try wymagaj(o.pokazywany(300.2) == nil && o.pokazywany(301) != nil && o.powieka(300.3) == 1, "Najpierw oko, potem widok.")
    let stary = o.pokazywany(302)
    o.przyjmij(agent(1, ["kroki": ["Szukam", "Czytam"], "ile": 2, "tekst": "Pierwsza strona"]), 303)
    o.przyjmij(agent(1, ["kroki": ["Szukam", "Czytam"], "ile": 2, "tekst": "Druga strona"]), 303.06)
    let mrugniecie = stride(from: 303.06, to: 304.5, by: 1 / 120.0).map { ($0, o.powieka($0)) }
    let zamkniecia = zip(mrugniecie, mrugniecie.dropFirst()).filter { $0.1 >= 0.5 && $1.1 < 0.5 }.count
    try wymagaj(zamkniecia <= 1 && mrugniecie.contains { $0.1 < 0.02 } && mrugniecie.last!.1 == 1, "Krok i jego widok to jedno mrugnięcie.")
    try wymagaj(zip(mrugniecie, mrugniecie.dropFirst()).allSatisfy { a, b in o.pokazywany(a.0) === o.pokazywany(b.0) || b.1 < 0.25 }
                && o.pokazywany(303.07) === stary && o.pokazywany(304) !== stary, "Widok zmienił się przy otwartym oku.")
    try wymagaj(o.powieka(303.1, spokojnie: true) == 1 && o.pokazywany(303.07, spokojnie: true) !== stary, "Ograniczenie ruchu: bez mrugania, widok od razu.")
    do { // widok szykuje się z boku: agent patrzy na poprzedni, dopóki następny nie jest gotowy
        Zdjecie.odRazu = false; defer { Zdjecie.odRazu = true }
        var z = OkoAgenta(1, 600)
        func doczekaj() { let kres = Date(timeIntervalSinceNow: 3); while z.ruchDo(620) == .infinity, Date() < kres { RunLoop.main.run(mode: .default, before: Date(timeIntervalSinceNow: 0.01)); z.odbierz(610) } }
        z.przyjmij(agent(1, ["tekst": "Pierwsza strona"]), 600)
        try wymagaj(z.pokazywany(605) == nil && z.ruchDo(605) == .infinity, "Oko nie czeka na widok, który się szykuje.")
        doczekaj(); let pierwszy = z.pokazywany(612)
        try wymagaj(pierwszy != nil && pierwszy!.width == Int(OkoAgenta.rozmiar.width * 2) && z.ruchDo(620) < 620, "Widok złożony z boku nie dotarł do oka.")
        z.przyjmij(agent(1, ["tekst": "Druga strona"]), 620)
        try wymagaj(z.pokazywany(620.5) === pierwszy, "Oko puściło stary widok, zanim nowy był gotowy.")
        doczekaj(); try wymagaj(z.pokazywany(625) !== pierwszy && z.pokazywany(625) != nil, "Nowy widok nie zastąpił starego.")
        z.przyjmij(agent(1, ["obraz": "/nie/ma/takiego.jpg"]), 630); doczekaj()
        try wymagaj(z.pokazywany(640) != nil && z.ruchDo(640) < 640, "Brakujący plik zatrzymał oko.")
    }
    for i in 3...7 {
        o.przyjmij(agent(1, ["kroki": (max(1, i - 3)...i).map { "Krok \($0)" }, "ile": i]), 305 + 0.15 * Double(i))
        for j in 0...20 {
            let w = o.wiersze(305 + 0.15 * Double(i) + 0.02 * Double(j), pomin: 0, spokojnie: false).filter { $0.jasnosc > 0.05 }
            try wymagaj(zip(w, w.dropFirst()).allSatisfy { $1.y - $0.y > 17 }, "Wiersze kroków nachodzą na siebie.")
        }
    }
    try wymagaj(o.wiersze(320, pomin: 0, spokojnie: false).filter { $0.jasnosc > 0.05 }.map(\.tekst) == ["Krok 7", "Krok 6"], "Zostają dwa ostatnie kroki.")

    var kilka = Podglad()
    kilka.przyjmij((1...6).map { agent($0) }, 400)
    kilka.pokaz(true, 400)
    let miejsca = kilka.oczy.indices.map { kilka.miejsce($0, szerokosc: 446, gora: 37) }
    try wymagaj(miejsca.count == 4 && zip(miejsca, miejsca.dropFirst()).allSatisfy { $0.maxY < $1.minY } && miejsca.allSatisfy { $0.maxX <= 446 - Napisy.odstep }
                && 37 + kilka.wysokosc + 30 < 300, "Cztery oczy nie mieszczą się w wyspie.")
    try wymagaj(kilka.wyszlo(3, 400.1) > kilka.wyszlo(0, 400.1) && kilka.wyszlo(3, 400.01, spokojnie: true) == 1, "Oczy powinny spadać po kolei, od najdalszego.")
    let dluga = OkoAgenta.kartka(String(repeating: "Tego dnia na dworcu stało sześć pociągów. ", count: 60))
    try wymagaj(dluga != nil && dluga!.height <= Int(OkoAgenta.rozmiar.height * 12) && OkoAgenta.kartka("a") != nil, "Kartka z tekstem jest za długa.")

    // ---- słowa ----
    let dlugi = String(repeating: "W folderze Dokumenty jest kopia. Plik można otworzyć w Podglądzie. ", count: 8)
    let odpowiedzi = [dlugi.trimmingCharacters(in: .whitespaces), "Nie takie samo. LexScope ma pełną treść ok. 21 tys. aktów, więc w samych przepisach jest szerszy od nas, ale jego dokumentacja nie wspomina o projektach ustaw z rządu, Sejmu, Senatu i od Prezydenta, które my pokazujemy.",
        "7 stycznia 1945 roku Montgomery zwołuje konferencję prasową i przedstawia bitwę tak, jakby to on osobiście uratował amerykańską 1. Armię.", "Hej, słucham.", "To jest."]
    for tekst in odpowiedzi {
        guard let u = Uklad(tekst) else { throw Blad("Brak układu: \(tekst)") }
        try wymagaj(u.tekst.replacingOccurrences(of: "\u{00A0}", with: " ") == tekst, "Układ zgubił słowa: \(u.tekst)")
        try wymagaj(u.nadmiar == 0 && u.wiersze.allSatisfy { w in w.allSatisfy { $0.x + szer($0.t, u.st, Uklad.waga($0.mocny)) <= u.W - 44 } }, "Cała odpowiedź ma być widoczna naraz i mieścić się w wyspie.")
        for (a, b) in zip(u.wiersze, u.wiersze.dropFirst()) {
            let ostatnie = String(a.last!.t.split(separator: " ").last!), nastepne = String(b[0].t.split(separator: " ")[0])
            try wymagaj(Napisy.przerwa(po: ostatnie, przed: nastepne) < 90, "Wiersz urwany w pół myśli: „\(a.last!.t)” / „\(b[0].t)”")
        }
    }
    let zaznaczona = Uklad("Najtaniej jest **LOT za 389 zł**, w czwartek.")!
    try wymagaj(zaznaczona.wiersze[0].map(\.mocny) == [false, true, false] && zaznaczona.wiersze[0][1].t == "LOT za 389 zł" && zaznaczona.wiersze[0][2].t.hasPrefix(","), "Zaznaczenie zgubiło brzeg: \(zaznaczona.wiersze[0]).")
    for ile in 1...40 { // „Anią” kończy się w każdym miejscu wiersza, także tam, gdzie przecinek już się nie mieści
        for w in Uklad(String(repeating: "n", count: ile) + " spotkanie o dziesiątej z panią **Anią**, a potem **zarząd**.", szerokosc: 446)!.wiersze { try wymagaj(!",.".contains(w[0].t.first!), "Wiersz zaczyna się od przecinka: \(w[0].t)") }
    }
    let samotne = Uklad("Wynik to 2 ** 8 i tyle.")!
    try wymagaj(!samotne.wiersze[0].contains { $0.mocny }, "Samotne gwiazdki zaznaczyły resztę zdania.")
    let wyjasnienie = Uklad("Powód jest jeden.\n- pierwszy punkt\n- drugi punkt\nKoniec.", dlugi: true, tytul: "Czemu")!
    try wymagaj(wyjasnienie.zostaje && wyjasnienie.punkty == [false, true, true, false] && zip(wyjasnienie.y, wyjasnienie.y.dropFirst()).allSatisfy { $1 - $0 > 20 }, "Wyjaśnienie ma mieć punkty i akapity.")
    let ogromny = Uklad(String(repeating: dlugi, count: 6), dlugi: true)!
    try wymagaj(ogromny.nadmiar > 0 && ogromny.H < 420, "Bardzo długi tekst ma się przewijać, a nie zasłaniać ekran.")
    let adres = "Plik: https://example.com/" + String(repeating: "bardzo-dlugi-adres/", count: 9)
    try wymagaj(Uklad(adres)!.wiersze.allSatisfy { $0.last!.x + szer($0.last!.t, 15) <= 482 }, "Długi adres wychodzi z notcha.")
    try wymagaj(Uklad("  \n ") == nil, "Pusta odpowiedź nie ma układu.")
    let c = Czytanie(Uklad(odpowiedzi[1])!.wiersze.map { $0.map(\.t).joined() }, od: 50)
    let klatki = stride(from: 50.0, to: 50 + c.trwa + 1, by: 1 / 120.0).map { ($0, c.chwila($0)) }
    try wymagaj(klatki.allSatisfy { abs($0.1.x) <= 1.001 && $0.1.y <= 1.001 } && klatki.last!.1.sila == 0 && c.chwila(50 + c.trwa - 0.05).sila < 0.01, "Sowa ma podnieść wzrok, zanim wyspa się zwinie.")
    try wymagaj(zip(klatki, klatki.dropFirst()).allSatisfy { abs($0.1.x - $1.1.x) < 0.32 }, "Źrenica skacze między wierszami.")
    try wymagaj(Double(odpowiedzi[1].count) / c.trwa < Czytanie.tempo, "Odpowiedź znika, zanim da się ją przeczytać.")
    let pytanie = "Sowa, sprawdź, gdzie zapisałam wczorajszy projekt, kiedy go ostatnio zmieniałam i czy mam kopię."
    try wymagaj(Napisy.cytat(pytanie) == "sprawdź, gdzie zapisałam wczorajszy projekt…", "Urwane polecenie: \(Napisy.cytat(pytanie))")
    try wymagaj(Napisy.akcja("Piszę „\(dlugi)”") == "Wpisuję tekst", "Za długi opis pisania.")
    let mowione = "więc chciałbym żebyś po prostu mógł się z nimi w jakiś sposób komunikować i żeby tekst w notchu nie przeszkadzał w pracy ani trochę".split(separator: " ")
    var przedtem: [String] = []
    for n in 1...mowione.count {
        let w = Napisy.wierszeMowy(mowione.prefix(n).joined(separator: " "), naZywo: true)
        try wymagaj(zip(przedtem, w).allSatisfy { $1.hasPrefix($0) }, "Słowo zmieniło miejsce w trakcie mówienia: \(w)")
        przedtem = w
    }
    let spotkanie = Napisy.wierszeMowy("Otwórz kalendarz i dodaj spotkanie z Anią jutro o dziesiątej.", naZywo: false)
    try wymagaj(spotkanie == ["„Otwórz kalendarz i dodaj spotkanie z Anią jutro", "o dziesiątej.”"], "Samotna litera ma iść ze swoim słowem do nowego wiersza: \(spotkanie)")
    try wymagaj(Napisy.wierszeMowy("Idź do sklepu i kup chleb z ziarnami", naZywo: false).count == 1, "Samotna litera w środku wiersza niczego nie łamie.")

    // ---- notch: co widać po jakiej wiadomości ----
    func nowa() -> (Dziupla, (Double, [String: Any]) -> Void, (Double) -> Void, () -> [[String: Any]]) {
        let d = Dziupla(notch: CGSize(width: 185, height: 38))
        var teraz = 2000.0, poszlo: [[String: Any]] = []
        d.wyslij = { poszlo.append($0) }
        d.guzik = { g in switch g { case .mikrofon: d.mikrofon.kliknij(); case .kamera: d.kamera.kliknij(); case .rozmowa: d.rozmowa.kliknij() } }
        d.krok(do: teraz)
        func czas(_ do_: Double) { while teraz < 2000 + do_ { teraz += 1 / 120.0; d.krok(do: teraz) } }
        return (d, { t, w in czas(t); d.przyjmij(w) }, czas, { poszlo })
    }
    let kroki = ["Otwieram panel", "Zmieniam adres", "Zapisuję", "Sprawdzam stronę"]
    do {
        let (d, mow, czas, _) = nowa()
        czas(1)
        try wymagaj(!d.rusza && d.pobudka == nil && !d.widacOczy && d.strefa == CGSize(width: 185, height: 38), "W spoczynku zegar stoi, a mysz łapie tylko sam notch.")
        mow(1, ["t": "slucha"]); czas(1.6)
        try wymagaj(d.widacOczy && d.W.x > 270 && d.plyn.cel == 38, "Gdy słucha, wychylają się oczy i słupki.")
        mow(2, ["t": "cisza"]); czas(4)
        try wymagaj(!d.rusza && !d.widacOczy, "Po odgłosie wraca do notcha i zegar staje.")
        mow(4, ["t": "slychac", "tekst": "Sowa, zmień"]); mow(4.5, ["t": "slyszy", "tekst": "Sowa, zmień adres."]); czas(6)
        try wymagaj(d.faza == .mysli && d.sw.count == 4 && d.strefa.height == 38, "Myślenie to świetliki, a pod wyspą da się klikać.")
        try wymagaj(d.sw.allSatisfy { abs($0.x.x) < 230 && $0.y.x > 40 && $0.y.x < 125 }, "Świetlik wyleciał z notcha.")
        mow(6, ["t": "plan", "kroki": kroki, "krok": 0]); mow(6.3, ["t": "dziala", "tekst": "Klikam „Panel”"]); czas(7.3)
        try wymagaj(d.faza == .plan && d.rz.count == 4 && d.krok == 0 && d.rz.allSatisfy { $0.a.x > 0.95 } && d.rz[0].pod.t == "Klikam „Panel”", "Plan ma stać cały, z akcją przy bieżącym kroku.")
        try wymagaj(zip(d.sw, d.rz).allSatisfy { abs($0.y.x - $1.y.x) < 14 }, "Każdy świetlik siada przy swoim kroku.")
        mow(8, ["t": "plan", "kroki": kroki, "krok": 2]); mow(8.1, ["t": "dziala", "tekst": "Klikam „Zapisz”"]); czas(12)
        try wymagaj(d.rz[0].pt.x > 0.99 && d.rz[1].pt.x > 0.99 && d.rz[3].pt.x == 0 && d.zwiniety.x > 0.99 && d.plyn.cel < 125, "Zrobione mają ptaszki, a plan po przeczytaniu oddaje ekran.")
        try wymagaj(d.sw[2].lata && abs(d.sw[2].x.x - (Dziupla.L + 5)) < 6, "Gdy po akcji jest cicho, świetlik krąży przy swoim kroku, a nie nad tekstem.")
        mow(12, ["t": "plan", "kroki": ["Otwieram stronę"] + kroki.dropFirst(), "krok": 2]); czas(12.1)
        try wymagaj(d.rz[0].t.t == "Otwieram stronę" && d.rz[0].pt.x > 0.99, "Poprawka słów cofnęła postęp.")
        mow(12.2, ["t": "slychac", "tekst": "yhm"]); mow(12.6, ["t": "cisza"]); czas(12.7)
        try wymagaj(d.faza == .plan && d.krok == 2, "Odgłos w trakcie pracy nie może zgubić planu.")
        d.rusz(-150, 20); czas(13.4)
        try wymagaj(d.zwiniety.cel == 0 && d.maleX.x > 0.9, "Kursor na wyspie rozwija plan i pokazuje iks.")
        mow(14, ["t": "odpowiedz", "tekst": "Gotowe, adres to **Leśna 4**."]); d.rusz(0, 600); czas(14.5)
        try wymagaj(d.faza == .odp && d.wchodzi() > 0.99 && d.schodzi.isEmpty && d.strefa.height > 60, "Odpowiedź widać od razu.")
        czas(19.5)
        try wymagaj(d.faza == nil && d.rz.isEmpty, "Po przeczytaniu wyspa się zwija.")
        czas(22)
        try wymagaj(!d.rusza && d.sw.isEmpty, "Po pracy nic już nie chodzi.")
    }
    do { // zgoda
        let (d, mow, czas, poszlo) = nowa()
        mow(0.1, ["t": "pyta", "tekst": "Wysłać do Ani: „Będę później”?", "krotko": "Wysłać do Ani?", "dymek": "Będę później"]); czas(0.5)
        let t = d.guzTak
        func na(_ r: CGRect) { d.rusz(r.midX, r.midY + d.dy) }
        na(t); d.wcisnij(); d.pusc(); czas(0.6)
        try wymagaj(d.zgoda == nil && poszlo().isEmpty, "Przycisk, który wyskoczył pod palcem, nie jest zgodą.")
        czas(1.5); na(t); d.wcisnij(); d.pusc(zywa: false); czas(1.6)
        try wymagaj(d.zgoda == nil && poszlo().isEmpty, "Program wyklikał zgodę.")
        try wymagaj(d.dlaCzytnika.contains { $0.id == "tak" && $0.nacisnij == nil } && d.dlaCzytnika.contains { $0.id == "nie" && $0.nacisnij == .nie }, "Zgody nie da się nacisnąć przez dostępność.")
        d.wcisnij(); d.pusc(zywa: true); czas(2)
        try wymagaj(d.zgoda == 1 && poszlo().count == 1 && poszlo()[0]["tak"] as? Bool == true, "Klik człowieka w „Tak” daje zgodę raz: \(poszlo()).")
        d.klik(.nie); try wymagaj(poszlo().count == 1, "Po zgodzie nie da się kliknąć jeszcze raz.")
        czas(6); mow(6, ["t": "pyta", "tekst": "Nacisnąć ⌘Q?"]); czas(7.2)
        try wymagaj(d.zgoda == nil && d.faza == .pyta && d.dymek.isEmpty, "Następne pytanie zaczyna od nowa.")
        d.klik(.nie, zywa: false); try wymagaj(d.zgoda == 0, "Odmówić może też czytnik ekranu.")
        czas(12); mow(12, ["t": "pyta", "tekst": "Kliknąć „Wyślij”?"]); czas(13); mow(13, ["t": "zgoda", "tak": true]); let ile = poszlo().count
        mow(13.01, ["t": "dziala", "tekst": "Klikam „Wyślij”"]); czas(13.2)
        try wymagaj(d.faza == .pyta && d.zgoda == 1 && poszlo().count == ile, "Zgoda głosem: „Tak” dopowiada się w notchu, a Sowa nie dostaje jej drugi raz.")
        czas(13.8); try wymagaj(d.faza == .robi && d.akcja == "Klikam „Wyślij”", "Praca, która czekała na „Tak”, rusza zaraz po nim.")
        mow(15, ["t": "pyta", "tekst": "Kliknąć „Usuń”?"]); czas(16); mow(16, ["t": "zgoda", "tak": true]); mow(16.01, ["t": "dziala", "tekst": "Klikam „Usuń”"]); mow(16.02, ["t": "slyszy", "tekst": "Nie, czekaj."])
        try wymagaj(d.faza == .mysli, "Nowe zdanie nie czeka, aż kartka odleci."); czas(17); try wymagaj(d.faza == .mysli, "Zaległa akcja nie zasłania nowego zdania.")
    }
    // ---- zdanie, które wciąż dochodzi ----
    do { // samotna litera od razu zaczyna nowy wiersz, a gdy okaże się początkiem słowa, zostaje tam, gdzie stoi
        let (d, mow, czas, _) = nowa(), poczatek = "Otwórz kalendarz i dodaj spotkanie z Anią jutro"
        mow(0.1, ["t": "slychac", "tekst": poczatek]); czas(0.8); try wymagaj(d.wierszeMowy.count == 1, "Początek ma się mieścić w jednym wierszu.")
        for (n, q) in [" o", " ob", " obok", " obok domu"].enumerated() {
            mow(0.9 + 0.3 * Double(n), ["t": "slychac", "tekst": poczatek + q])
            try wymagaj(d.slowa.map(\.rzad) == Array(repeating: 0, count: 8) + Array(repeating: 1, count: d.slowa.count - 8), "„\(q)” zmieniło wiersz: \(d.wierszeMowy)")
        }
        mow(2.4, ["t": "slyszy", "tekst": poczatek + " obok domu."]); try wymagaj(d.wierszeMowy == ["„" + poczatek, "obok domu.”"], "Koniec zdania niczego nie przestawia: \(d.wierszeMowy)")
        mow(6, ["t": "spoczynek"]); mow(7, ["t": "slychac", "tekst": poczatek + " obok domu"]); try wymagaj(d.wierszeMowy.count == 2 && d.wierszeMowy[0].hasSuffix("obok"), "Nowe zdanie układa się od nowa: \(d.wierszeMowy)")
    }
    do { // krok zrobiony, zanim się skończyło
        let (d, mow, czas, _) = nowa()
        mow(0.1, ["t": "slychac", "tekst": "Otwórz Safari"]); mow(0.6, ["t": "slychac", "tekst": "Otwórz Safari", "robi": "Otwieram Safari"]); czas(1.2)
        try wymagaj(d.faza == .slychac && d.robione.t == "Otwieram Safari" && d.aRobione.x > 0.95 && d.sw.count == 1, "Krok zrobiony w trakcie zdania staje pod słowami, przy swoim świetle.")
        let y = d.yRobione.x
        mow(1.3, ["t": "slychac", "tekst": "Otwórz Safari i znajdź przepis", "robi": "Otwieram Safari"]); mow(1.8, ["t": "slyszy", "tekst": "Otwórz Safari i znajdź przepis."])
        try wymagaj(d.faza == .robi && d.rz.first?.t.t == "Otwieram Safari" && d.krokStoi, "Po zdaniu ten sam krok jest pierwszym krokiem pracy.")
        czas(1.9); try wymagaj(abs(d.rz[0].y.x - y) < 0.5 && d.aRobione.x > 0.95, "Krok, który już stał, nie rusza się z miejsca: \(d.rz[0].y.x) zamiast \(y).")
        mow(2.5, ["t": "dziala", "tekst": "Wpisuję „przepis”"]); czas(3); try wymagaj(d.rz[0].t.t == "Wpisuję „przepis”", "Następna akcja zmienia ten sam krok.")
        mow(4, ["t": "odpowiedz", "tekst": "Jest."]); czas(12); mow(12, ["t": "slychac", "tekst": "A teraz"]); czas(13)
        try wymagaj(!d.maRobione && d.aRobione.x == 0, "Nowe zdanie zaczyna się bez kroku z poprzedniego.")
        mow(13, ["t": "slychac", "tekst": "A teraz otwórz", "robi": "Otwieram Pocztę"]); mow(13.4, ["t": "slychac", "tekst": "A teraz jednak nie"]); czas(14)
        try wymagaj(!d.maRobione && abs(d.plyn.cel - d.dy - d.wysokosc(.slychac)) < 0.01 && d.aRobione.x == 0, "Krok, z którego nic nie wyszło, schodzi razem ze swoim miejscem.")
    }
    for koniec in ["Otwórz kalendarz i dodaj spotkanie z Anią jutro o dziesiątej.", "Otwórz kalendarz."] { // stał pod dwoma wierszami: gdy te maleją w jeden, krok podjeżdża, a nie znika i wraca
        let (d, mow, czas, _) = nowa(), zdanie = "Otwórz kalendarz i dodaj spotkanie z Anią jutro o dziesiątej"
        func krok() -> [Zapis.Napis] {
            let c = CGContext(data: nil, width: 900, height: 600, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
            let z = Zapis(); Pedzel.zapis = z; defer { Pedzel.zapis = nil }; d.rysuj(c, cien: false); return z.napisy.filter { $0.t == "Otwieram Kalendarz" }
        }
        mow(0.1, ["t": "slychac", "tekst": "Otwórz kalendarz", "robi": "Otwieram Kalendarz"]); mow(0.8, ["t": "slychac", "tekst": zdanie, "robi": "Otwieram Kalendarz"]); czas(2)
        let nisko = krok()[0].pole.midY; var bylo = nisko, swiatlo = d.sw[0].y.x, skok: CGFloat = 0, skokSwiatla: CGFloat = 0, zapas = CGFloat.infinity, zawsze = true
        mow(2, ["t": "slyszy", "tekst": koniec])
        for i in 0...96 {
            czas(2 + Double(i) / 120); let k = krok()
            guard k.count == 1, k[0].a > 0.99 else { zawsze = false; break }
            skok = max(skok, abs(k[0].pole.midY - bylo)); skokSwiatla = max(skokSwiatla, abs(d.sw[0].y.x - swiatlo)); zapas = min(zapas, d.dol - d.rz[0].y.x)
            bylo = k[0].pole.midY; swiatlo = d.sw[0].y.x
        }
        try wymagaj(zawsze, "Krok, który już stał, ani na chwilę nie gaśnie.")
        try wymagaj(skok < 3 && skokSwiatla < 5, "Krok i jego światło podjeżdżają, a nie przeskakują: o \(skok) i \(skokSwiatla) w jednej klatce.")
        try wymagaj(zapas > 20, "Krawędź nie wyprzedza kroku, który nad nią jedzie: \(zapas).")
        try wymagaj(abs(nisko - bylo) > 19 && abs(d.rz[0].y.x - 73) < 0.5, "Na koniec krok stoi zaraz pod cytatem: \(d.rz[0].y.x).")
    }
    do { // rozpoznawanie poprawia słowa, które już stoją
        let (d, mow, czas, _) = nowa()
        mow(0.1, ["t": "slychac", "tekst": "ty pobra plik i za"]); czas(1); mow(1, ["t": "slychac", "tekst": "Ty, pobrać plik i Safari"])
        try wymagaj(d.slowa[0].napis.t == "ty" && d.slowa[0].t == "Ty," && d.slowa[1].napis.t == "pobra", "Szersze słowo czeka, aż następne zrobi mu miejsce.")
        try wymagaj(d.ginace.map(\.t) == ["za"], "„pobra” rośnie w „pobrać”, a „za” gaśnie, zanim wejdzie „Safari”: \(d.ginace.map(\.t)).")
        czas(1.6); try wymagaj(!d.slowa.contains { $0.czeka } && zip(d.slowa, d.slowa.dropFirst()).allSatisfy { abs($1.x.x - $0.x.x - $0.szeroko) < 0.1 }, "Po poprawce każde słowo stoi zaraz za poprzednim.")
        mow(2, ["t": "slychac", "tekst": "Ty, pobrać plik i Safari, a potem otwórz jeszcze ustawienia"]); let drugi = d.slowa.firstIndex { $0.rzad == 1 }!
        czas(2.03); try wymagaj(d.slowa[drugi].od >= 2002.03, "Drugi wiersz wchodzi dopiero, gdy krawędź zrobi mu miejsce.")
        czas(2.6); try wymagaj(d.slowa[drugi].od < 2002.4, "Drugi wiersz nie doczekał się miejsca.")
    }
    do { // pod widgetem jedzie jak taśma
        let (d, mow, czas, _) = nowa()
        mow(0.1, ["t": "widget", "nr": 1, "rodzaj": "lista", "tytul": "Zakupy", "pozycje": [["t": "Chleb", "z": false]]]); mow(1.5, ["t": "slychac", "tekst": "dopisz do tej listy jeszcze masło"]); czas(2.2)
        try wymagaj(d.tasma.cel == 0, "Krótkie zdanie stoi w stopce od początku.")
        mow(2.2, ["t": "slychac", "tekst": "dopisz do tej listy jeszcze masło i dwa duże pomidory na jutro"]); czas(2.22); let ruszyla = d.tasma.x; czas(2.3)
        try wymagaj(d.tasma.cel > 40 && ruszyla < d.tasma.cel * 0.05 && d.mglaTasmy.x > 5, "Taśma rusza miękko, a nowe słowa wyłaniają się z ciemności.")
        czas(3.2); try wymagaj(d.tasma.x == d.tasma.cel && d.mglaTasmy.x < 0.01, "Gdy taśma stoi, ostatnie słowo świeci w całości.")
    }
    do { // „Cofnij” przychodzi, gdy kursor trzyma otwartą listę agentów
        let (d, mow, czas, _) = nowa()
        mow(0.1, ["t": "agenci", "numery": [1], "opisy": [["numer": 1, "nazwa": "Loty", "krok": "Szukam", "etapow": 3, "etap": 0]]]); d.rusz(0, 10); czas(1.5)
        try wymagaj(d.tresc == .skrzydla, "Kursor na notchu ma otworzyć listę agentów: \(d.tresc)."); mow(1.6, ["t": "cofnij", "nr": 3, "tekst": "Jeździsz na rowerze", "pamiec": true, "ile": 5.0])
        try wymagaj(d.maCofke && !d.skrz && !d.schodzi.isEmpty, "Lista agentów ma zejść, a nie zniknąć w jednej klatce.")
        czas(2.6); try wymagaj(d.schodzi.isEmpty && d.cofki[0].a.x > 0.9, "Gdy lista zgaśnie, wchodzi „Cofnij”: \(d.cofki[0].a.x).")
    }
    // ---- teksty, których nikt się nie spodziewa ----
    do {
        let odwrotnie = "Wysłać 10 zł do \u{202E}ilaK\u{202C}?", rodzina = "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}", polskie = "Zażółć gęślą jaźń „tak” - 5 €, 21 °C → ✓"
        try wymagaj(Napisy.oczysc(polskie) == polskie && Napisy.oczysc(rodzina) == rodzina && Napisy.oczysc("a\r\nb\rc\u{2028}d\te") == "a\nb\nc\nd e", "Zwykły tekst i emoji przechodzą nietknięte: \(Napisy.oczysc("a\r\nb\rc\u{2028}d\te").debugDescription).")
        try wymagaj(Napisy.oczysc(odwrotnie) == "Wysłać 10 zł do ilaK?" && Napisy.oczysc("a\u{0}\u{7}\u{200B}\u{FEFF}b") == "ab", "Znak „pisz wspak” zostaje w pytaniu o zgodę.")
        try wymagaj(Napisy.oczysc("a" + String(repeating: "\u{0301}", count: 40)).unicodeScalars.count == 4 && Napisy.oczysc(String(repeating: "ą", count: 9000)).count == 6001, "Stos znamion i tekst bez końca trzeba przyciąć.")
        let w = Napisy.oczyszczona(["tekst": "a\u{200B}b", "kod": "x\ty\u{200B}", "dane": ["t": "a\u{200B}b"], "lista": [["t": "c\u{202E}d"]], "n": 3])
        try wymagaj(w["tekst"] as? String == "ab" && w["kod"] as? String == "x\ty\u{200B}" && (w["dane"] as? [String: String])?["t"] == "a\u{200B}b" && (w["lista"] as? [[String: String]])?[0]["t"] == "cd" && w["n"] as? Int == 3, "Czyści się tekst do czytania, a nie program mini aplikacji: \(w).")

        let sciezka = "/a\u{200E}b\u{AD}c", sc = Napisy.oczyszczona(["sciezka": sciezka, "obraz": sciezka, "zdjecia": [["plik": sciezka, "opis": sciezka]]]), zd = (sc["zdjecia"] as? [[String: String]])?[0]
        try wymagaj(sc["sciezka"] as? String == sciezka && sc["obraz"] as? String == sciezka && zd?["plik"] == sciezka && zd?["opis"] == "/abc", "Ścieżka ma zostać, jaka jest, a podpis się czyści: \(sc).")
        do { // plik z niewidocznym znakiem w nazwie też ma się otworzyć
            let plik = FileManager.default.temporaryDirectory.appendingPathComponent("sowa-\(getpid())-ko\u{AD}t\u{200E}.png"); defer { try? FileManager.default.removeItem(at: plik) }
            guard let c = CGContext(data: nil, width: 8, height: 6, bitsPerComponent: 8, bytesPerRow: 0, space: Zdjecie.barwy, bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue), let o = c.makeImage(),
                  let cel = CGImageDestinationCreateWithURL(plik as CFURL, "public.png" as CFString, 1, nil) else { throw Blad("Nie ma z czego zrobić zdjęcia do próby.") }
            CGImageDestinationAddImage(cel, o, nil); guard CGImageDestinationFinalize(cel) else { throw Blad("Nie można zapisać zdjęcia do próby.") }
            let (d, mow, czas, _) = nowa()
            mow(0.1, ["t": "widget", "nr": 1, "rodzaj": "zdjecia", "zdjecia": [["plik": plik.path, "opis": "Kot"]]]); czas(1)
            try wymagaj(d.widget?.opis == "Kot", "Zdjęcie z niewidocznym znakiem w nazwie pliku ma się pokazać.")
        }

        for pusty in ["", " \u{00A0}\n\t ", "**", "\n- \n"] {
            let (d, mow, czas, _) = nowa()
            mow(0.1, ["t": "slyszy", "tekst": "Która godzina?"]); mow(0.6, ["t": "odpowiedz", "tekst": pusty]); czas(1.2)
            try wymagaj(d.faza == nil && d.odp == nil, "Pusta odpowiedź \(pusty.debugDescription) nie otwiera pustej wyspy.")
            mow(2, ["t": "odpowiedz", "tekst": pusty, "tytul": "Sam tytuł", "dlugie": true]); czas(3)
            try wymagaj(d.faza == .odp && d.odp?.tekst.hasPrefix("Sam") == true && d.odp?.tytul == "", "Odpowiedź z samym tytułem \(pusty.debugDescription) pokazuje tytuł.")
        }
        let dlugie = String(repeating: "Bardzo długi tekst, który nigdy się nie kończy. ", count: 90), zlepek = String(repeating: "ążśźęćńół", count: 500)
        for t in [dlugie, zlepek] {
            let u = Uklad(t, pytanie: true)!
            try wymagaj(u.wiersze.count == 7 && u.wysokosc < 140 && u.wiersze.last!.first!.t.hasSuffix("…") && u.wiersze.allSatisfy { w in w.last!.x + szer(w.last!.t, 16.5) <= 446 - 44 + 0.5 }, "Pytanie bez końca ma siedem wierszy i wielokropek: \(u.wiersze.count), \(u.wysokosc).")
            let mowa = Napisy.wierszeMowy(t, naZywo: false); try wymagaj(mowa.allSatisfy { Napisy.szer($0, Napisy.pismo(15)) <= Napisy.kolumna + 0.5 }, "Podyktowane słowo dłuższe niż wiersz wystaje.")
            let c = Cofka(nr: 1, tekst: t, pamiec: true, guzik: t, ile: 5, potem: t); try wymagaj(c.wiersze.count == 2 && c.w < 175 && c.wiersze.allSatisfy { szer($0, 15) <= Dziupla.pracaW - 44 - c.w - 17 }, "Wiersz z „Cofnij” wystaje: \(c.w), \(c.wiersze.map { szer($0, 15) }).")
        }
        let hebr = Uklad("Po hebrajsku to **בוקר טוב**, czyli dobry poranek.")!.slowka
        try wymagaj(hebr.contains { $0.t == "בוקר טוב" } && zip(hebr, hebr.dropFirst()).allSatisfy { a, b in a.y != b.y || a.x < b.x }, "Tekst pisany od prawej stoi w zdaniu w całości: \(hebr.map(\.t)).")
    }

    // ---- odpowiedź, która dochodzi w trakcie czytania ----
    let calosci = ["Masz dziś trzy spotkania. Pierwsze o dziesiątej z **Anią**, potem zarząd, a ostatnie dopiero o szesnastej.", "Tak. Jutro.",
        "Najtaniej jest **LOT za 389 zł**, w czwartek. W piątek ta sama trasa kosztuje już **520 zł**, a w sobotę nic nie leci. Kupić na czwartek?",
        "Zostały trzy rzeczy.\n- zapłacić rachunek za prąd\n- odpisać Kasi w sprawie soboty i zapytać, czy bierze psa, bo wtedy jedziemy autem\n- kupić bilety\nResztę masz zrobioną.",
        "Zapis: https://example.com/bardzo-dlugi-adres/ktory/nie/miesci/sie/w/jednym/wierszu/i/ciagnie/sie/dalej/az/do/konca. Otworzyć go?"]
    var dopisane = 0
    for calosc in calosci {
        let znaki = Array(calosc), porzadna = Uklad(calosc)!
        for i in 1..<znaki.count where znaki[i] == " " || znaki[i] == "\n" {
            let poczatek = String(znaki[..<i])
            guard let a = Uklad(poczatek), let u = a.dopisz(calosc) else {
                // „o”, „w” skleja się z następnym słowem, a niedomknięte zaznaczenie dopiero zaświeci: wtedy odpowiedź układa się od nowa.
                try wymagaj(sierotki(poczatek + " x") != poczatek + " x" || poczatek.components(separatedBy: "**").count % 2 == 0 || poczatek.hasSuffix("\n-"), "Początek „\(poczatek)” nie przyjął reszty."); continue
            }
            dopisane += 1
            func prawy(_ k: Uklad.Kawalek) -> CGFloat { k.x + szer(k.t, u.st, Uklad.waga(k.mocny)) }
            let partie = u.wiersze.joined().map(\.partia)
            func jawnie(_ t: String) -> String { t.replacingOccurrences(of: " ", with: "·").replacingOccurrences(of: "\u{00A0}", with: "_") }
            try wymagaj(u.tekst == porzadna.tekst, "Dopisywanie zgubiło słowa po „\(poczatek)”:\n\(jawnie(u.tekst))\n\(jawnie(porzadna.tekst))")
            try wymagaj(u.st == a.st && u.W == a.W && zip(a.y, u.y).allSatisfy { $0 == $1 } && zip(a.wiersze, u.wiersze).allSatisfy { s, n in n.count >= s.count && zip(s, n).allSatisfy { $0.t == $1.t && $0.x == $1.x && $1.partia == 0 } },
                        "Słowa, które ktoś już czyta, zmieniły miejsce po „\(poczatek)”.")
            try wymagaj(u.wiersze.allSatisfy { w in w.allSatisfy { prawy($0) <= u.W - 44 } && zip(w, w.dropFirst()).allSatisfy { prawy($0) <= $1.x + 0.01 } }, "Dopisane słowa nachodzą na stare albo wystają: „\(poczatek)”.")
            try wymagaj(zip(partie, partie.dropFirst()).allSatisfy { $1 == $0 || $1 == $0 + 1 } && zip(u.y, u.y.dropFirst()).allSatisfy { $1 - $0 > 20 }, "Dopisane wiersze mają wchodzić po kolei: \(partie).")
        }
    }
    try wymagaj(dopisane > 50, "Za mało sprawdzonych podziałów: \(dopisane).")
    try wymagaj(Uklad("Tak.")!.dopisz("Nie. Jutro.") == nil && Uklad("Tak.")!.dopisz("Tak. " + String(repeating: "Bardzo długie wyjaśnienie, dlaczego tak. ", count: 30)) == nil && Uklad("Tak.", dlugi: true)!.dopisz("Tak. Jutro.") == nil,
                "Inna odpowiedź, za długa albo z tytułem układa się od nowa.")
    do { // pierwsze zdanie od razu, reszta w trakcie czytania
        let (d, mow, czas, poszlo) = nowa()
        let poczatek = "Masz dziś trzy spotkania.", calosc = poczatek + " Pierwsze o dziesiątej z Anią, potem zarząd, a ostatnie dopiero o szesnastej, więc obiad zjesz spokojnie."
        mow(0.1, ["t": "slyszy", "tekst": "Co mam dziś w kalendarzu?"]); mow(1.5, ["t": "odpowiedz", "tekst": poczatek, "dalej": true]); let nr = d.odpNr
        var najjasniej: CGFloat = 0; for i in 30...55 { czas(1.5 + Double(i) / 120); najjasniej = max(najjasniej, d.sw.map(\.j.x).max() ?? 0) }
        try wymagaj(najjasniej < 0.05, "Gdy reszta przychodzi szybko, światło nie zdąży mrugnąć: \(najjasniej).")
        czas(2.9); let k = d.odp!.wiersze[0][0]
        try wymagaj(d.sw.count == 1 && d.sw[0].j.x > 0.5 && abs(d.sw[0].x.x - (d.odp!.L + szer(k.t, 16) + 13)) < 1 && abs(d.sw[0].y.x - 47) < 1, "Na końcu zdania ma świecić, że to nie wszystko.")
        mow(3, ["t": "odpowiedz", "tekst": calosc])
        try wymagaj(d.odpNr == nr && d.schodzi.isEmpty && !d.pisana && d.zegary.count == 3 && d.odp!.wiersze[0][0].x == k.x, "Reszta ma dojść za słowami, które stoją, a nie w nowej odpowiedzi.")
        var kolejno = true, zaWczesnie = false
        for i in 1...80 {
            czas(3 + Double(i) / 120)
            for (n, z) in d.zegary.enumerated() where z > 0 {
                kolejno = kolejno && (n == 0 || d.zegary[n - 1] > z)
                zaWczesnie = zaWczesnie || d.sw.contains { $0.j.x > 0.12 } || z < 0.02 && d.odp!.gora + d.odp!.y[n] > d.dol - 14
            }
        }
        try wymagaj(kolejno && !zaWczesnie && d.zegary.allSatisfy { $0 > 0.2 }, "Dopisane wiersze wchodzą po kolei, gdy światło zgasło, a krawędź zrobiła im miejsce: \(d.zegary).")
        try wymagaj(abs(d.czytanie!.od - 2001.5) < 0.02, "Wzrok, który jeszcze czyta początek, ma czytać dalej bez skoku: \(d.czytanie!.od)."); let koniec = d.czytanie!.od + d.czytanie!.trwa - 2000
        try wymagaj(koniec > 3 + Double(calosc.count - poczatek.count) / Czytanie.tempo, "Reszta znika, zanim da się ją przeczytać: \(koniec).")
        czas(koniec - 0.1); try wymagaj(d.faza == .odp, "Odpowiedź znikła za wcześnie."); czas(koniec + 1.5); try wymagaj(d.faza == nil && !d.pisana && d.zegary.isEmpty && !d.rusza, "Po przeczytaniu wyspa ma się zwinąć: \(d.coRusza ?? "").")

        mow(20, ["t": "odpowiedz", "tekst": poczatek, "dalej": true]); czas(32); try wymagaj(d.faza == .odp && d.sw.first?.j.x ?? 0 > 0.5, "Póki Sowa pisze dalej, początek nie znika.")
        mow(32, ["t": "odpowiedz", "tekst": calosc]); let chwila = d.czytanie!.chwila(2032.01), dlugosci = d.czytanie!.dlugosci
        try wymagaj(d.czytanie!.od > 2029 && chwila.sila == 1 && dlugosci[0] >= poczatek.count, "Po długim czekaniu wzrok rusza od nowych słów, a nie od ich końca."); czas(33)
        mow(33, ["t": "odpowiedz", "tekst": "Tak. Zrobione.", "dalej": true]); try wymagaj(d.odpNr == nr + 2 && !d.schodzi.isEmpty && d.zegary.isEmpty, "Inna odpowiedź wchodzi za poprzednią.")
        czas(34); let ile = poszlo().count; d.klik(.x); czas(34.6); mow(34.6, ["t": "odpowiedz", "tekst": "Tak. Zrobione. Nic więcej."]); czas(35)
        try wymagaj(d.faza == nil && poszlo().count == ile + 1, "Reszta odpowiedzi, którą ktoś schował, nie otwiera wyspy drugi raz.")
        mow(35, ["t": "odpowiedz", "tekst": "Tak. Zrobione. Nic więcej."]); czas(35.5); try wymagaj(d.faza == .odp, "Schowana odpowiedź zablokowała następną.")
        mow(36, ["t": "odpowiedz", "tekst": "Już.", "dalej": true]); mow(36.5, ["t": "slyszy", "tekst": "A jutro?"]); mow(37, ["t": "odpowiedz", "tekst": "Już. Jutro nic."]); try wymagaj(d.zegary.isEmpty && !d.pisana, "Nowe polecenie kończy starą odpowiedź.")
    }
    do { // to samo pod widgetem: pierwszy wiersz stoi, a pod nim robi się miejsce na drugi
        let (d, mow, czas, _) = nowa()
        mow(0.1, ["t": "widget", "nr": 7, "rodzaj": "tablica", "tytul": "Zakupy", "wiersze": [[["pozycja": "Chleb", "z": false]], [["pozycja": "Masło", "z": false]]]]); czas(2)
        mow(2, ["t": "odpowiedz", "tekst": "Dopisane.", "dalej": true]); let nr = d.odpNr; czas(3.2)
        func pierwszy() -> CGFloat { d.yStopki - d.wierszyStopki.x * 21 }
        let stoi = pierwszy(); var najdalej: CGFloat = 0
        try wymagaj(d.stopka == .odp && d.sw.first?.j.x ?? 0 > 0.5 && abs(d.sw[0].y.x - d.yStopki) < 1, "Pod widgetem też świeci, że to nie wszystko.")
        mow(3.2, ["t": "odpowiedz", "tekst": "Dopisane. Na liście masz już pięć rzeczy, a ostatnia z nich to świeża bazylia."])
        for i in 0...90 { czas(3.2 + Double(i) / 120); najdalej = max(najdalej, abs(pierwszy() - stoi)) }
        try wymagaj(d.odpNr == nr && d.stopka == .odp && d.odp!.wiersze.count == 2 && d.wierszyStopki.x > 0.99 && najdalej < 0.6 && d.zegary.allSatisfy { $0 > 0.2 }, "Pierwszy wiersz pod widgetem podskoczył: \(najdalej).")
        mow(4.5, ["t": "odpowiedz", "tekst": "Dobrze.", "dalej": true]); mow(5, ["t": "odpowiedz", "tekst": "Dobrze. " + String(repeating: "Tu jest wyjaśnienie na więcej niż dwa wiersze. ", count: 3)]); czas(6)
        try wymagaj(d.naWierzchu == .odp && d.odpNr == nr + 2 && d.zegary.isEmpty, "Odpowiedź, która nie mieści się pod widgetem, wchodzi na wierzch jak nowa.")
    }
    do { // program klika przez dostępność albo wysyła zdarzenia myszy: wyłączyć i zaostrzyć może, odwrotnie nie
        let (d, _, czas, poszlo) = nowa()
        czas(0.5)
        let wlaczone: [() -> Bool] = [{ d.mikrofon.wl }, { d.kamera.wl }, { d.rozmowa.wl }]   // z podanym typem, bo Swift z Xcode 16 go tu nie zgadnie
        for (i, wl) in wlaczone.enumerated() {
            if wl() { d.klik(.guz(i), zywa: false) }
            try wymagaj(!wl() && d.dlaCzytnika[i].nacisnij == nil, "Program ma móc wyłączyć \(Guzik.allCases[i]).")
            d.klik(.guz(i), zywa: false); if i < 2 { d.klik(.mik, zywa: false) }; try wymagaj(!wl(), "Program włączył \(Guzik.allCases[i]).")
            d.klik(.guz(i)); try wymagaj(wl() && d.dlaCzytnika[i].nacisnij == .guz(i), "Człowiek ma móc włączyć \(Guzik.allCases[i])."); if i > 0 { d.klik(.guz(i), zywa: false); try wymagaj(!wl(), "Program ma móc wyłączyć.") }
        }
        d.klik(.guz(3)); czas(2); let o = 3, y = Dziupla.rzad(o) + d.dy; try wymagaj(d.suwaki[o].klucz == "pytania" && d.suwaki[o].opis(d.suwaki[o].v.cel) == "pyta przy ryzyku" && d.suwaki[o].opis(0) == "tryb auto", "Czwarty suwak to ostrożność, a tryb auto trzeba dopiero włączyć.")
        func przesun(_ v: CGFloat, _ wcisnal: Bool, _ puscil: Bool) { d.rusz(Dziupla.suwX(d.suwaki[o].v.cel), y); d.wcisnij(zywa: wcisnal); d.rusz(Dziupla.suwX(v), y); d.pusc(zywa: puscil) }
        func ustawien() -> Int { poszlo().filter { $0["t"] as? String == "ustaw" }.count }
        przesun(1, false, false); try wymagaj(d.suwaki[o].v.cel == 1 && ustawien() == 1, "Program ma móc podnieść ostrożność.")
        for (a, b) in [(false, false), (false, true), (true, false)] { przesun(0, a, b); try wymagaj(d.suwaki[o].v.cel == 1 && ustawien() == 1, "Program zmniejszył ostrożność.") }
        try wymagaj(!d.przestaw(o, -1) && d.suwaki[o].v.cel == 1 && ustawien() == 1 && d.przestaw(o - 1, -1), "Czytnik ekranu nie zmniejsza ostrożności, a resztę przestawia.")
        przesun(0, true, true); try wymagaj(d.suwaki[o].v.cel == 0 && ustawien() == 3, "Człowiek ma móc zmniejszyć ostrożność."); try wymagaj(d.przestaw(o, 1) && abs(d.suwaki[o].v.cel - 1.0 / 3) < 0.001, "W górę wolno każdemu.")
        d.przestaw(o, 1); d.przestaw(o, 1); let przedtem = ustawien() // dwa wciśnięcia pod rząd i czytnik w trakcie chwytu: niższa wartość nigdy nie udaje zatwierdzonej
        d.rusz(Dziupla.suwX(1), y); d.wcisnij(zywa: false); d.rusz(Dziupla.suwX(0), y); d.wcisnij(zywa: false); d.pusc(zywa: false)
        try wymagaj(d.suwaki[o].v.cel == 1 && ustawien() == przedtem, "Podwójne wciśnięcie zmniejszyło ostrożność.")
        d.rusz(Dziupla.suwX(1), y); d.wcisnij(zywa: false); d.rusz(Dziupla.suwX(0), y); d.przestaw(o, 1); d.pusc(zywa: false)
        try wymagaj(d.suwaki[o].v.cel == 1 && poszlo().last?["v"] as? Double == 1, "Czytnik w trakcie chwytu zmniejszył ostrożność.")
        d.rusz(Dziupla.suwX(1), y); d.wcisnij(zywa: false); d.rusz(Dziupla.suwX(0), y); d.wcisnij(zywa: true); d.pusc(zywa: true)
        try wymagaj(d.suwaki[o].v.cel == 0, "Po czyimś chwycie człowiek dalej może zmniejszyć ostrożność.")
    }
    do { // minutnik mówi, że już nie odlicza, a nowa rozdzielczość go nie zatrzymuje
        let (d, mow, czas, poszlo) = nowa()
        func schowane() -> [String] { poszlo().filter { $0["t"] as? String == "schowaj" }.map { "\($0["co"] ?? "")\($0["nr"] ?? "")" } }
        for nr in 1...3 { mow(0.1, ["t": "widget", "nr": nr, "rodzaj": "minutnik", "tytul": "Nr \(nr)", "sekundy": 100.0, "schowana": true]) }; czas(1)
        try wymagaj(d.zywe.count == 3 && d.widget == nil, "Schowany minutnik od razu mija w uchu."); d.klik(.zywyX(1)); try wymagaj(schowane() == ["minutnik2"], "Iks w skrzydłach ma powiedzieć, że minutnik nie żyje: \(schowane()).")
        d.klik(.zywy(0)); czas(2); d.klik(.widget(0)); try wymagaj(poszlo().last?["t"] as? String == "minutnik_zostalo" && abs((poszlo().last?["sekundy"] as? Double ?? 0) - 158) < 1.1, "Dołożona minuta: \(poszlo().last ?? [:]).")
        d.klik(.x); czas(3); try wymagaj(schowane() == ["minutnik2", "widget1"] && d.zywe.count == 2, "Iks na otwartym odsyła go do ucha.")
        d.klik(.zywy(1)); czas(4); d.klik(.widget(1)); try wymagaj(schowane() == ["minutnik2", "widget1", "widget3", "minutnik3"] && d.zywe.count == 1, "Stop kończy odliczanie: \(schowane()).")
        czas(6); d.rusz(0, 10); czas(7); try wymagaj(d.skrz, "Skrzydła się nie otworzyły.")
        let zostalo = (d.zywe[0] as! Minutnik).zostalo
        d.zmienNotch(CGSize(width: 220, height: 38)); d.maNotch = true
        let wzor = Dziupla(notch: CGSize(width: 220, height: 38)); wzor.krok(do: 2000); wzor.przyjmij(["t": "widget", "nr": 1, "rodzaj": "minutnik", "tytul": "Nr 1", "sekundy": 100.0, "schowana": true]); wzor.rusz(0, 10); for i in 0...240 { wzor.krok(do: 2000 + Double(i) / 120) }
        try wymagaj(d.W.x == wzor.W.cel && d.plyn.h.x == wzor.plyn.cel && zip(d.guz, wzor.guz).allSatisfy { $0.x == $1.x } && d.W.stoi && d.plyn.stoi && d.strefa == wzor.strefa, "Po zmianie rozdzielczości wyspa stoi od razu na nowym miejscu: \(d.W.x) i \(wzor.W.cel).")
        czas(8); try wymagaj(d.zywe.count == 1 && abs((d.zywe[0] as! Minutnik).zostalo - zostalo + 1) < 0.05, "Minutnik stanął przy zmianie rozdzielczości.")
        d.rusz(0, 900); d.klik(.zywyX(0)); d.maNotch = false; d.zmienNotch(Rysownik.bezNotcha); czas(11)
        try wymagaj(d.strefa == .zero && !d.rusza, "Bez notcha schowana Sowa nie łapie myszy: \(d.strefa)."); d.rusz(0, 5); czas(12); try wymagaj(!d.skrz, "Bez notcha kursor w pasku menu nie otwiera skrzydeł.")
        mow(12, ["t": "slucha"]); czas(13); try wymagaj(d.skrz && d.strefa.width > 180, "Gdy ją widać, działa jak zwykle."); d.rusz(0, 900); mow(13, ["t": "spoczynek"]); czas(17); try wymagaj(d.strefa == .zero, "Po wszystkim znowu nie łapie myszy.")
    }
    if let e = NSScreen.screens.first { // okna, których nikt nie widzi
        let r = Rysownik(ekran: e, ekrany: [e], naEkranie: false)
        for n in [CGSize(width: 226, height: 38), nil, CGSize(width: 185, height: 32)] {
            r.stan(na: e, notch: n); let notch = n ?? Rysownik.bezNotcha
            let okno: CGRect = r.panel.frame, ekran: CGRect = e.frame, wysoko: CGFloat = 680 + notch.height - 32
            try wymagaj(r.dziupla.notch == notch && okno.maxY == ekran.maxY && okno.midX == ekran.midX && okno.height == wysoko, "Okno nie poszło za notchem: \(okno).")
            try wymagaj(r.widok.frame.size == okno.size && r.widok.notch.frame.size == okno.size && !r.panel.isVisible, "Obraz nie poszedł za oknem: \(r.widok.frame).")
            r.dziupla.krok(do: 5000); r.dziupla.krok(do: 5001)
            let nadEkranem: Bool = r.strefa.minY > ekran.maxY; try wymagaj(nadEkranem == (n == nil), "Pas dla myszy: \(r.strefa).")
        }
    }
    do { // skrzydła i panel
        let (d, _, czas, poszlo) = nowa()
        d.rusz(0, 10); czas(0.05); d.rusz(0, 500); czas(0.6)
        try wymagaj(!d.skrz, "Kursor w przelocie niczego nie otwiera.")
        d.rusz(0, 10); czas(1.6)
        try wymagaj(d.skrz && d.strefa.width > 500, "Najazd otwiera skrzydła.")
        try wymagaj((0..<4).allSatisfy { d.co(d.guz[$0].x + 20, 30 + d.dy) == .guz($0) } && d.co(0, 40) == nil, "Trzy przyciski po lewej i duży po prawej.")
        d.rusz(d.guz[3].x + 60, 40); d.wcisnij(); d.pusc(); czas(3)
        try wymagaj(d.panel && d.plyn.cel > 360, "Ustawienia wypływają z notcha.")
        d.rusz(0, 900); czas(30)
        try wymagaj(d.panel && d.plyn.cel > 360 && !d.rusza, "Panel nie znika sam i nic przy tym nie kosztuje: \(d.coRusza ?? "stoi"), \(d.plyn.cel).")
        let y = Dziupla.rzad(2) + d.dy
        d.rusz(Dziupla.suwX(0.25), y); d.wcisnij(); for i in 0...30 { d.rusz(Dziupla.suwX(0.25 + 0.6 * CGFloat(i) / 30), y); czas(30 + 0.02 * Double(i)) }
        let nut = poszlo().filter { $0["t"] as? String == "ustaw" }.count
        d.pusc(); czas(32)
        try wymagaj(nut == 0 && d.suwaki[2].v.x == 0.75, "Suwak ze stopniami siada na stopniu i mówi o tym dopiero po puszczeniu: \(d.suwaki[2].v.x).")
        try wymagaj(poszlo().last?["co"] as? String == "namysl" && poszlo().last?["v"] as? Double == 0.75, "Nie wysłano ustawienia: \(poszlo().last ?? [:]).")
        d.rusz(Dziupla.przelX(1) + 40, Dziupla.przelY + d.dy); d.wcisnij(); d.rusz(0, 900); d.pusc()
        try wymagaj(d.przelaczniki[1].wl, "Puszczony obok przycisk niczego nie zmienia.")
        let rzad = d.przelaczniki.indices.map { (Dziupla.przelX($0), Dziupla.przelX($0) + Dziupla.przelW($0)) }
        try wymagaj(rzad.count == Dziupla.nazwyPrzel.count && rzad[0].0 == -243 && abs(rzad[3].1 - 243) < 0.01 && zip(rzad, rzad.dropFirst()).allSatisfy { abs($1.0 - $0.1 - 8) < 0.01 } && d.przelaczniki.indices.allSatisfy { Dziupla.przelW($0) - szer(d.przelaczniki[$0].nazwa, 14) > 44 }, "Cztery przełączniki od brzegu do brzegu, każdy z miejscem na oko: \(rzad).")
        let ekranX = Dziupla.przelX(3) + 40, ekranY = Dziupla.przelY + d.dy
        try wymagaj(!d.przelaczniki[3].wl && d.przelaczniki[3].p.x == 1 && d.dlaCzytnika.first { $0.id == "widzi" }?.nacisnij == nil, "Widzenie ekranu zaczyna wyłączone.")
        d.rusz(ekranX, ekranY); d.wcisnij(zywa: false); d.pusc(zywa: false)
        try wymagaj(!d.przelaczniki[3].wl && poszlo().last?["co"] as? String == "namysl", "Patrzeć na ekran każe Sowie tylko człowiek, a nie program, który klika.")
        d.wcisnij(); d.pusc()
        try wymagaj(d.przelaczniki[3].wl && poszlo().last?["co"] as? String == "widzi" && poszlo().last?["v"] as? Bool == true, "Kliknięcie włącza widzenie ekranu: \(poszlo().last ?? [:]).")
        d.przyjmij(["t": "ustawienia", "widzi": true, "patrzy": false]); try wymagaj(d.przelaczniki[3].wl && d.przelaczniki[3].p.cel == 0.8, "Włączone, ale nie patrzy: oko jest przymknięte.")
        d.przyjmij(["t": "ustawienia", "widzi": true, "patrzy": true]); try wymagaj(d.przelaczniki[3].p.cel == 0, "Patrzy: oko jest otwarte.")
        d.wcisnij(zywa: false); d.pusc(zywa: false); try wymagaj(!d.przelaczniki[3].wl && poszlo().last?["v"] as? Bool == false, "Wyłączyć może każdy.")
        func jezyk(_ i: Int) { d.rusz(Dziupla.jezykX(i) + 40, Dziupla.jezykY + d.dy); d.wcisnij(); d.pusc() }
        func otwarte() -> [Int] { d.jezyki.indices.filter { d.jezyki[$0].wl && d.jezyki[$0].p.cel == 0 } }
        try wymagaj(d.jezyki.map(\.nazwa) == ["Polski", "English", "Español"] && otwarte() == [0], "Trzy języki, a otwarte jest oko przy tym, który jest teraz: \(otwarte()).")
        let ile = poszlo().count; jezyk(0); try wymagaj(poszlo().count == ile && otwarte() == [0], "Kliknięcie w wybrany język niczego nie zmienia.")
        jezyk(1); try wymagaj(otwarte() == [1] && poszlo().count == ile + 1 && poszlo().last?["co"] as? String == "jezyk" && poszlo().last?["v"] as? String == "en", "Język nie dotarł do Sowy: \(poszlo().last ?? [:]).")
        d.przyjmij(["t": "ustawienia", "jezyk": "es"]); try wymagaj(otwarte() == [2], "Wybór z Pythona widać od razu: \(otwarte()).")
        d.przyjmij(["t": "ustawienia", "jezyk": "??"]); try wymagaj(otwarte() == [2], "Nieznany język nie gasi żadnego oka.")
        try wymagaj(d.co(-242, Dziupla.jezykY + d.dy) == .jezyk(0) && d.co(242, Dziupla.jezykY + d.dy) == .jezyk(2) && d.co(0, Dziupla.przelY + d.dy) != .jezyk(1), "Płytka z językami jest klikana od brzegu do brzegu.")
        d.przyjmij(["t": "ustawienia", "jezyk": "pl", "plany": (1...5).map { ["nr": $0, "kiedy": "jutro \($0):00", "co": "Coś", "blisko": 0.5] as [String: Any] }]); czas(32.5)
        try wymagaj(d.plany[0].y.cel - Dziupla.planH / 2 > Dziupla.jezykY + 19 && d.plany[4].y.cel + Dziupla.planH / 2 < d.plyn.cel && d.plyn.cel < 680, "Pięć planów mieści się pod językami i na wyspie: \(d.plyn.cel).")
        d.przyjmij(["t": "ustawienia", "plany": [[String: Any]]()])
        d.rusz(0, 900)
        d.przyjmij(["t": "odpowiedz", "tekst": "Tak."]); czas(33)
        try wymagaj(d.plyn.cel < 100 && d.panel, "Odpowiedź na chwilę zakrywa panel."); czas(38)
        try wymagaj(d.plyn.cel > 360, "Panel wraca po odpowiedzi.")
        d.rusz(d.guz[3].x + 130, 40); d.wcisnij(); d.pusc(); czas(38.2); d.rusz(0, 900); czas(42)
        try wymagaj(!d.panel && !d.skrz && !d.rusza, "Iks zamyka panel, a skrzydła składają się same.")
    }
    do { // widgety, cofanie, agenci, plik
        let (d, mow, czas, poszlo) = nowa()
        mow(0.1, ["t": "widget", "nr": 1, "rodzaj": "minutnik", "tytul": "Makaron", "sekundy": 9.0]); czas(1)
        try wymagaj(d.naWierzchu == .widget && d.zywe.count == 1, "Minutnik się nie pokazał."); czas(7)
        try wymagaj(d.widget == nil && d.zywe[0].uj.x > 0.9 && abs((d.zywe[0] as! Minutnik).zostalo - 2.1) < 0.1, "Po chwili minutnik schodzi do ucha."); czas(9.5)
        try wymagaj((d.widget as? Minutnik)?.gotowy == true && d.zywe.isEmpty && poszlo().contains { $0["t"] as? String == "minutnik" }, "Koniec czasu ma otworzyć notch.")
        d.klik(.x); czas(12)
        try wymagaj(d.widget == nil && !d.zajeta, "Iks chowa widget.")
        mow(12, ["t": "widget", "rodzaj": "wykres", "punkty": [["x": "a", "y": 1.0]]]); mow(12, ["t": "widget", "rodzaj": "zdjecia", "zdjecia": [["plik": "/nie/ma"]]]); mow(12, ["t": "widget", "rodzaj": "cos"])
        try wymagaj(d.widget == nil, "Zepsuty widget nie ma się pokazać.")
        mow(12.02, ["t": "slyszy", "tekst": "Pokaż zakupy"]); mow(12.04, ["t": "dziala", "tekst": "Zastanawiam się", "mysli": true]); mow(12.06, ["t": "widget", "nr": 6, "rodzaj": "lista", "pozycje": [["t": "mleko"]]])
        try wymagaj(d.naWierzchu == .widget, "Widget pokazuje się od razu, nie po ostatnim słowie."); mow(12.07, ["t": "dziala", "tekst": "Zastanawiam się", "mysli": true]); try wymagaj(d.naWierzchu == .widget, "Samo myślenie go nie zasłania.")
        mow(12.08, ["t": "dziala", "tekst": "Klikam „Kup”"]); try wymagaj(d.naWierzchu == .widget && d.stopka == .robi && d.strefa.height == 38, "Dalsza praca idzie do stopki, a pod widgetem da się klikać."); mow(12.09, ["t": "spoczynek"]); try wymagaj(d.stopka == nil && d.widget != nil, "Po pracy znika stopka, nie widget.")
        mow(12.1, ["t": "widget", "nr": 7, "rodzaj": "lista", "tytul": "Zakupy", "pozycje": [["t": "mleko"], ["t": "chleb", "z": true]]]); czas(13)
        d.klik(.widget(0)); try wymagaj(poszlo().last?["z"] as? Bool == true && poszlo().last?["i"] as? Int == 0, "Odhaczona pozycja nie dotarła do Sowy.")
        mow(13, ["t": "slyszy", "tekst": "Sowa, a teraz zapisz"]); try wymagaj(d.widget != nil && d.stopka == .mysli, "Pytanie o widget nie może go zdjąć.")
        mow(13.1, ["t": "dziala", "tekst": "Klikam „Zapisz”"]); try wymagaj(d.widget == nil && d.naWierzchu == .robi && poszlo().last?["t"] as? String == "schowaj", "Dopiero nowa praca na ekranie zdejmuje stary widget.")
        mow(13.5, ["t": "odpowiedz", "tekst": "Proszę."]); mow(13.6, ["t": "cofnij", "nr": 3, "tekst": "Ania woli wiadomości", "pamiec": true, "ile": 1.0]); czas(15)
        try wymagaj(d.maCofke && d.co(Dziupla.R - 20, d.cofkaY + d.dy) == .cofnij, "Pod odpowiedzią ma być „Nie zapamiętuj”.")
        czas(19); try wymagaj(d.cofki.isEmpty && poszlo().contains { $0["t"] as? String == "zapamietane" }, "Bez cofnięcia światło wpada Sowie w oko.")
        mow(24, ["t": "cofnij", "nr": 4, "tekst": "Okna ułożone", "ile": 5.0]); czas(25); d.klik(.cofnij); czas(29)
        try wymagaj(poszlo().last?["t"] as? String == "cofnij" && poszlo().last?["nr"] as? Int == 4 && d.cofki.isEmpty, "Cofnięcie nie doszło: \(poszlo().last ?? [:]).")
        mow(30, ["t": "agenci", "numery": [1, 2], "opisy": [["numer": 1, "nazwa": "Ceny", "krok": "Szukam", "etapow": 3, "etap": 1]]]); czas(31)
        try wymagaj(d.agenci.map(\.nazwa) == ["Ceny", ""] && d.widacOczy && d.W.cel >= 185 + 124, "Agenci mają swoje świetliki w uchu.")
        d.rusz(0, 10); czas(32.5); d.rusz(230, Dziupla.wierszX(0) + 8 + d.dy); d.wcisnij(); d.pusc()
        try wymagaj(poszlo().last?["t"] as? String == "agent_stop" && poszlo().last?["nr"] as? Int == 1, "Iks przy agencie ma go zatrzymać.")
        d.rusz(0, 900); mow(33, ["t": "agenci", "numery": [Int]()]); czas(37)
        try wymagaj(d.agenci.isEmpty && !d.rusza, "Po agentach nic nie zostaje.")
        d.wlecze = true; d.rusz(0, 60); czas(38)
        try wymagaj(d.blisko > 0.9 && d.strefa.height > 80 && d.dz.x > 0.8, "Sowa otwiera dziób na plik."); d.rusz(0, 400); czas(38.6)
        try wymagaj(d.blisko == 0 && d.strefa.height == 38, "Dalej od notcha plik można upuścić gdzie indziej.")
        d.upusc(nil); mow(38.7, ["t": "widget", "rodzaj": "plik", "tytul": "umowa.pdf", "czynnosci": ["Streść"]]); try wymagaj(d.widget == nil, "Najpierw przełyka."); czas(40)
        try wymagaj((d.widget as? KartaPliku)?.nazwa == "umowa.pdf", "Po połknięciu pokazuje, co można zrobić z plikiem.")
    }
    do { // zgoda w środku planu
        let (d, mow, czas, _) = nowa()
        mow(0.1, ["t": "slyszy", "tekst": "Wyślij faktury"]); mow(0.5, ["t": "plan", "kroki": Array(kroki.prefix(3)), "krok": 0]); mow(0.6, ["t": "dziala", "tekst": "Klikam „Edit”"])
        mow(3, ["t": "plan", "kroki": Array(kroki.prefix(3)), "krok": 2]); mow(3.1, ["t": "pyta", "tekst": "Wysłać?"]); mow(12, ["t": "zgoda", "tak": true]); mow(12.6, ["t": "dziala", "tekst": "Klikam „Wyślij”"]); czas(13.4)
        try wymagaj(d.naWierzchu == .plan && d.sw.count >= 3 && d.sw[2].j.x > 0.4 && abs(d.sw[2].x.x - (Dziupla.L + 5)) < 12, "Po zgodzie świetlik wraca do swojego kroku.")
        mow(14, ["t": "slyszy", "tekst": "i zapisz", "dopisek": true]); czas(14.5); mow(15, ["t": "dziala", "tekst": "Klikam „Zapisz”"]); czas(16)
        try wymagaj(d.sw.count >= d.rz.count && d.sw[d.krok].j.x > 0.2, "Dopowiedzenie w trakcie pracy nie gubi świateł.")
    }
    do { // mini aplikacje pisane przez Sowę
        let (d, mow, czas, poszlo) = nowa()
        func ap(_ kod: String, _ nr: Int = 1, _ wiecej: [String: Any] = [:]) -> [String: Any] { ["t": "widget", "rodzaj": "aplikacja", "nr": nr, "nazwa": "proba\(nr)", "tytul": "Próba", "kod": kod].merging(wiecej) { $1 } }
        func ostatni(_ t: String) -> [String: Any]? { poszlo().last { $0["t"] as? String == t } }
        func app() -> MiniAplikacja { d.widget as! MiniAplikacja }
        func klik(_ napis: String) throws { guard let g = d.widget?.guziki.first(where: { $0.napis == napis }) else { throw Blad("Nie ma przycisku „\(napis)”.") }; d.rusz(g.pole.midX, g.pole.midY + d.dy); d.wcisnij(); d.pusc() }
        for (zly, dlaczego) in [("widok = () => [", "składnia"), ("widok = () => nieMa.x", "nieznana nazwa"), ("stan.x = 1", "brak widoku"), ("while (true) {}", "pętla na starcie"), ("widok = () => { for (;;) {} }", "pętla w widoku")] {
            let przed = Date(); mow(0.1, ap(zly))
            try wymagaj(d.widget == nil && !(ostatni("aplikacja_blad")?["blad"] as? String ?? "").isEmpty && Date().timeIntervalSince(przed) < 2.5, "Zepsuty program (\(dlaczego)) ma tylko powiedzieć, co jest nie tak.")
        }
        try wymagaj((ostatni("aplikacja_blad")?["blad"] as? String ?? "").contains("za długo"), "Pętla ma mieć zrozumiały powód: \(ostatni("aplikacja_blad") ?? [:]).")
        mow(1, ap("stan.n ??= 5; popros('samo z siebie'); function widok() { return [{ liczba: stan.n, opis: 'sztuk' }, { przyciski: ['Dodaj', 'Zapytaj'], po: i => i ? popros('ile to ' + stan.n) : stan.n++ }, { suwak: stan.n, od: 0, do: 10, krok: 1, nazwa: 'Ile', po: v => stan.n = v }] }")); czas(2.5)
        try wymagaj(d.naWierzchu == .widget && ostatni("aplikacja_gotowa")?["nr"] as? Int == 1 && ostatni("popros") == nil, "Program sam z siebie o nic nie prosi.")
        try klik("Dodaj"); try wymagaj(ostatni("aplikacja_stan")?["stan"] as? String == #"{"n":6}"#, "Stan ma się zapisać: \(ostatni("aplikacja_stan") ?? [:])."); czas(3)
        try wymagaj(d.widget!.opis.contains("6: sztuk"), "Widok nie nadążył za stanem: \(d.widget!.opis).")
        d.klik(.widget(1), zywa: false); try wymagaj(ostatni("popros") == nil, "Program wyklikał polecenie."); try klik("Zapytaj"); try wymagaj(ostatni("popros")?["tekst"] as? String == "ile to 6", "Klik człowieka ma dojść do Sowy.")
        let tor = d.widget!.guziki.first { $0.napis == "Ile" }!.pole
        d.rusz(tor.midX, tor.midY + d.dy); d.wcisnij(); for i in 0...20 { d.rusz(tor.midX + (tor.width / 2 - 17) * CGFloat(i) / 20, tor.midY + d.dy); czas(3 + 0.02 * Double(i)) }; d.pusc(); czas(4.5)
        try wymagaj(d.widget!.opis.contains("10: sztuk") && ostatni("aplikacja_stan")?["stan"] as? String == #"{"n":10}"#, "Suwak programu nie działa: \(d.widget!.opis).")
        d.rusz(0, 900); czas(7); try wymagaj(!d.rusza, "Otwarta aplikacja bez ruchu ma nic nie kosztować: \(d.coRusza ?? "").")
        mow(7.1, ["t": "slyszy", "tekst": "Która godzina?"]); try wymagaj(d.naWierzchu == .widget && d.stopka == .mysli, "Pytanie nie zasłania aplikacji."); mow(7.5, ["t": "odpowiedz", "tekst": "Dziesiąta."]); try wymagaj(d.stopka == .odp, "Krótka odpowiedź stoi pod aplikacją."); czas(13)
        try wymagaj(d.naWierzchu == .widget && d.stopka == nil && d.widget is MiniAplikacja, "Po odpowiedzi zostaje sama aplikacja.")
        mow(13.1, ["t": "slyszy", "tekst": "Otwórz pocztę"]); mow(13.2, ["t": "dziala", "tekst": "Otwieram Pocztę"]); try wymagaj(d.naWierzchu == .robi && d.widget is MiniAplikacja, "Praca na ekranie zasłania aplikację."); mow(13.3, ["t": "spoczynek"]); try wymagaj(d.naWierzchu == .widget, "Aplikacja wraca, gdy Sowa skończy.")
        d.klik(.x); czas(14); try wymagaj(d.widget == nil && d.zywe.isEmpty && ostatni("aplikacja_koniec") != nil, "Aplikacja, która nie ma po co żyć, kończy się iksem.")
        mow(15, ap("stan.s ??= 0; co(1, () => stan.s++); ucho = () => stan.s + ' s'; dostaje = x => { stan.s = x.ile; if (x.ile > 90) pokaz(); }; widok = () => [{ wielki: ucho() }]", 2, ["stan": #"{"s":40}"#])); czas(17)
        d.klik(.x); czas(20.2); try wymagaj(d.widget == nil && d.zywe.count == 1 && d.widacOczy && d.zywe[0].wiersz.glowne == "45 s", "Żyjąca aplikacja liczy dalej w uchu notcha: \(d.zywe.first?.wiersz.glowne ?? "-").")
        try wymagaj(!d.rusza && (d.pobudka ?? 0) > d.T, "Między tyknięciami zegar stoi: \(d.coRusza ?? "").")
        mow(21, ["t": "aplikacja", "nr": 2, "dane": ["ile": 91]]); czas(21.5); try wymagaj(d.widget != nil && ostatni("aplikacja_stan")?["stan"] as? String == #"{"s":91}"#, "Wiadomość od Sowy ma dojść do programu.")
        mow(22, ["t": "aplikacja", "nr": 2, "zamknij": true]); try wymagaj(d.widget == nil && d.zywe.isEmpty, "Sowa może zamknąć swoją aplikację.")
        mow(23, ap("pobierz('https://przyklad.pl.obcy.com/x', d => stan.d = d === null ? 'nie' : 'tak'); pobierz('http://przyklad.pl/', d => stan.e = 1); widok = () => [{ tekst: 'd: ' + stan.d }]", 3, ["adresy": ["przyklad.pl", "localhost", "192.168.1.1"]])); czas(24)
        try wymagaj(d.widget!.opis.contains("d: nie") && app().adresy == ["przyklad.pl"], "Program wyszedł poza listę adresów: \(app().adresy), \(d.widget!.opis).")
        mow(25, ap("let x = 0; widok = () => [{ plotno: 100, ruch: true, rysuj: p => { x += p.dt; p.kolo(20 + x, 50, 9, 'miod'); if (x > 1) throw new Error('bum'); } }]", 4)); czas(27)
        try wymagaj((ostatni("aplikacja_blad")?["blad"] as? String ?? "").contains("bum"), "Błąd w trakcie rysowania ma dojść do Sowy."); czas(28); try wymagaj(d.widget == nil, "Program, który ciągle się psuje, ma zniknąć.")
        // Zwłoka zaczęta dopiero kliknięciem: tak czeka na swój ruch przeciwnik w grze.
        mow(30, ap("stan.k ??= 'ty'; widok = () => [{ wielki: stan.k }, { przyciski: ['Ruch', 'Za długo'], po: i => { stan.k = 'myślę'; za(i ? 9 : 0.5, () => stan.k = 'ja') } }, { plotno: 60, rysuj: p => {}, dotyk: (x, y, co, w, h) => { stan.wys = h } }]", 5)); czas(32)
        try klik("Ruch"); czas(32.2); try wymagaj(d.widget!.opis.contains("myślę") && (d.pobudka ?? 0) > d.T, "Zegar gry ma obudzić notch."); czas(33.5); try wymagaj(d.widget!.opis.contains("ja"), "Zwłoka zaczęta po otwarciu aplikacji nie doszła: \(d.widget!.opis).")
        d.klik(.x); czas(34); try wymagaj(!d.zywe.contains { $0.nr == 5 }, "Gra, która na nic nie czeka, kończy się iksem.")
        mow(35, ap("stan.k ??= 'ty'; widok = () => [{ wielki: stan.k }, { przycisk: 'Czekaj', po: () => za(6, () => stan.k = 'już') }]", 6)); czas(37); try klik("Czekaj"); d.klik(.x); czas(39)
        try wymagaj(d.zywe.contains { $0.nr == 6 }, "Aplikacja, która na coś czeka, zostaje w uchu."); czas(44); try wymagaj(!d.zywe.contains { $0.nr == 6 } && ostatni("aplikacja_koniec")?["nr"] as? Int == 6 && ostatni("aplikacja_stan")?["stan"] as? String == #"{"k":"już"}"#, "A gdy się doczeka, znika sama.")
        // Zapis z tablicy działa też w programie, a czego notch nie zna, o tym Sowa dowiaduje się od razu.
        mow(50, ap("stan.osoby ??= 3; widok = () => [{ liczba: stan.osoby * 10, opis: 'zł' }, { licznik: 'osoby', nazwa: 'Osoby', od: 1, do: 9, krok: 1 }, { przelacznik: 'mapa', nazwa: 'Mapa' }, { wybor: 'gdzie', opcje: ['Góry', 'Morze'], wartosc: 'Góry' }, { przyciski: [{ napis: 'Wyzeruj', akcja: () => { stan.osoby = 1 } }, { napis: 'Wyślij Oli', polecenie: 'Wyślij Oli wynik', glowny: true }] }, { hologram: 1 }]", 7)); czas(51.5)
        try wymagaj((ostatni("aplikacja_gotowa")?["uwagi"] as? [String])?.first?.contains("{hologram}") == true, "Nieznany element: \(ostatni("aplikacja_gotowa") ?? [:]).")
        try klik("Osoby: więcej"); czas(52); try klik("Morze"); czas(52.5); try klik("Mapa"); czas(53)
        try wymagaj(d.widget!.opis.replacingOccurrences(of: "\u{00A0}", with: " ").contains("40: zł") && d.widget!.opis.contains("Morze") && (ostatni("aplikacja_stan")?["stan"] as? String ?? "").contains(#""mapa":true"#), "Suwak, wybór i przełącznik związane nazwą: \(d.widget!.opis), \(ostatni("aplikacja_stan") ?? [:]).")
        try klik("Wyślij Oli"); try wymagaj(ostatni("popros")?["tekst"] as? String == "Wyślij Oli wynik", "Przycisk z poleceniem: \(ostatni("popros") ?? [:])."); try klik("Wyzeruj"); czas(54); try wymagaj(d.widget!.opis.contains("10: zł"), "Przycisk z akcją: \(d.widget!.opis).")
        d.klik(.x)
        mow(55, ["t": "widget", "nr": 20, "rodzaj": "lista", "tytul": "Zakupy", "pozycje": [["t": "chleb"], ["t": "masło"]]]); mow(55.5, ap("za(4, () => { stan.g = 1; pokaz() }); widok = () => [{ wielki: stan.g ? 'gotowe' : 'parzy się' }, { przycisk: 'Dobrze', po: zamknij }]", 9, ["schowana": true])); czas(57)
        try wymagaj(d.widget?.nr == 20 && d.zywe.contains { $0.nr == 9 }, "Schowana aplikacja ma nie zasłaniać listy."); czas(60.5); try wymagaj(app().nr == 9 && d.podSpodem?.nr == 20 && d.widget!.opis.contains("gotowe"), "Program ma sam wyjść na wierzch: \(d.widget?.nr ?? -1).")
        try klik("Dobrze"); czas(61); try wymagaj(d.widget?.nr == 20 && d.podSpodem == nil && ostatni("aplikacja_koniec")?["nr"] as? Int == 9, "Po programie, który sam wyszedł na wierzch, ma wrócić to, co było."); d.klik(.x)
        let dlugi = String(repeating: "zakupy ", count: 2000)
        mow(61.1, ap("widok = () => [{ wielki: 'm' + (stan.t ?? '').length }]", 10, ["stan": "{\"t\":\"\(dlugi)\"}"])); czas(61.8)
        try wymagaj(d.widget?.opis.contains("m14000") == true, "Długi stan aplikacji ma wrócić cały, bo ucięty przepada razem ze wszystkim, co w niej było: \(d.widget?.opis ?? "-")."); d.klik(.x)
        MiniAplikacja.naMinute = 0; defer { MiniAplikacja.naMinute = 30 } // żadna prośba nie wychodzi do sieci: każda jest ponad miarę
        mow(62, ap("stan.n ??= 0; const f = d => { stan.n++; if (d === null) pobierz('https://przyklad.pl/x', f) }; pobierz('https://przyklad.pl/x', f); widok = () => [{ wielki: 'n' + stan.n }]", 8, ["adresy": ["przyklad.pl"]])); czas(71)
        try wymagaj(d.widget?.opis.contains("n4") == true, "Program, który od razu próbuje znowu, ma czekać między próbami: \(d.widget?.opis ?? "-").")
        d.klik(.x); mow(72, ap("stan.n ??= 0; const f = () => { stan.n++; for (let i = 0; i < 9; i++) pobierz('https://przyklad.pl/x', f) }; f(); widok = () => [{ wielki: 'n' + stan.n }]", 11, ["adresy": ["przyklad.pl"]])); czas(78.5)
        try wymagaj((2...40).contains(Int(d.widget?.opis.filter(\.isNumber) ?? "") ?? 0), "Odmowy nie mogą się mnożyć: \(d.widget?.opis ?? "-").")
    }
    do { // program, który musi pomyśleć, nie zatrzymuje notcha
        Zdjecie.odRazu = false; defer { Zdjecie.odRazu = true }
        let d = Dziupla(notch: CGSize(width: 185, height: 38)); var poszlo: [[String: Any]] = [], najdluzej = 0.0
        d.wyslij = { poszlo.append($0) }
        func rob(_ co: () -> Void) { let od = CACurrentMediaTime(); co(); najdluzej = max(najdluzej, CACurrentMediaTime() - od) }
        func czas(_ ile: Double) { let koniec = CACurrentMediaTime() + ile; while CACurrentMediaTime() < koniec { rob { d.krok(do: CACurrentMediaTime()) }; RunLoop.main.run(until: Date().addingTimeInterval(0.004)) } }
        func ap(_ kod: String, _ nr: Int) { rob { d.przyjmij(["t": "widget", "rodzaj": "aplikacja", "nr": nr, "nazwa": "mysli\(nr)", "tytul": "", "kod": "const licz = ms => { const t = Date.now(); while (Date.now() - t < ms); };" + kod]) } }
        func ostatni(_ t: String) -> [String: Any]? { poszlo.last { $0["t"] as? String == t } }
        func klik(_ napis: String) throws { guard let g = d.widget?.guziki.first(where: { $0.napis == napis }) else { throw Blad("Nie ma przycisku „\(napis)”.") }; d.rusz(g.pole.midX, g.pole.midY + d.dy); rob { d.wcisnij(); d.pusc() } }
        d.krok(do: CACurrentMediaTime())
        ap("licz(200); stan.k ??= ''; widok = () => [{ wielki: 'k' + stan.k }, { przyciski: ['Myśl', 'Raz', 'Pętla'], po: i => { if (i === 0) { licz(250); stan.k += 'M' } else if (i === 1) stan.k += 'r'; else for (;;) {} } }]", 1)
        try wymagaj(d.widget == nil && najdluzej < 0.1, "Program, który długo wstaje, zatrzymał notch na \(najdluzej) s."); czas(0.6)
        try wymagaj(d.widget?.opis.contains("k") == true && ostatni("aplikacja_gotowa")?["nr"] as? Int == 1 && ostatni("aplikacja_gotowa")?["wysokosc"] as? Int ?? 0 > 60, "Program, który skończył liczyć, ma wejść sam: \(poszlo.last ?? [:]).")
        try klik("Myśl"); czas(0.05); try klik("Raz"); try klik("Raz"); try wymagaj(d.widget!.opis.hasPrefix("k"), "Do końca rachunku widać to, co było."); czas(0.6)
        try wymagaj(najdluzej < 0.1 && d.widget!.opis.contains("kMrr") && ostatni("aplikacja_stan")?["stan"] as? String == #"{"k":"Mrr"}"#, "Kliknięcia w trakcie liczenia mają poczekać na swoją kolej: \(d.widget!.opis), najdłużej \(najdluzej) s.")
        try klik("Pętla"); czas(1.2); try wymagaj(najdluzej < 0.1 && (ostatni("aplikacja_blad")?["blad"] as? String ?? "").contains("za długo") && d.widget != nil, "Pętla ma się przerwać sama, a notch iść dalej: \(najdluzej) s, \(poszlo.last ?? [:]).")
        try klik("Myśl"); czas(0.02); rob { d.klik(.x) }; czas(0.7) // zamknięta w trakcie rachunku: zapisuje to, co policzyła, i dopiero kończy
        try wymagaj(d.widget == nil && d.zywe.isEmpty && ostatni("aplikacja_stan")?["stan"] as? String == #"{"k":"MrrM"}"# && poszlo.last?["t"] as? String == "aplikacja_koniec" && najdluzej < 0.1, "Zamknięcie w trakcie rachunku zgubiło stan albo zatrzymało notch: \(poszlo.suffix(2)).")
        ap("stan.k ??= []; const a = { przycisk: 'Lewy', po: () => { stan.k.push('lewy') } }, b = { przycisk: 'Prawy', po: () => { stan.k.push('prawy') } }; widok = () => { if (!stan.z) return [a, b, { przycisk: 'Zamień', po: () => { stan.z = 1 } }]; licz(200); return [b, a]; }", 2); czas(0.4)
        try klik("Zamień"); czas(0.06); try klik("Lewy"); czas(0.8)
        try wymagaj(((ostatni("aplikacja_stan")?["stan"] as? String) ?? "").contains(#"["lewy"]"#) && d.widget!.guziki.map(\.napis) == ["Prawy", "Lewy"], "Klik ma trafić w to, co było widać, a nie w to, co weszło na to miejsce: \(ostatni("aplikacja_stan") ?? [:]).")
        rob { d.klik(.x) }; czas(0.3)
        ap("stan.n ??= 0; za(0.2, () => { licz(200); stan.n = 1; za(0.1, () => { stan.n = 2 }) }); widok = () => [{ wielki: 'n' + stan.n }, { plotno: 80, ruch: true, rysuj: p => { p.kolo(p.czas * 20, 40, 5, 'miod') } }]", 3); czas(0.3)
        rob { d.klik(.x) }; czas(0.05); try wymagaj(d.zywe.count == 1, "Aplikacja, która właśnie liczy, jeszcze nie kończy."); czas(0.8)
        try wymagaj(d.zywe.isEmpty && ostatni("aplikacja_stan")?["stan"] as? String == #"{"n":2}"# && ostatni("aplikacja_koniec")?["nr"] as? Int == 3 && najdluzej < 0.1, "Zwłoka, która liczy, ma dojść do końca: \(ostatni("aplikacja_stan") ?? [:]), \(najdluzej) s.")
        ap("const f = n => n ? 1 + f(n - 1) : 0; widok = () => [{ wielki: 'w' + f(8000) }]", 4); czas(0.4); try wymagaj(d.widget?.opis.contains("w8000") == true, "Głęboka rekurencja ma się zmieścić na stosie: \(poszlo.last ?? [:]).")
        func watkow() -> Int { var l: thread_act_array_t?, n: mach_msg_type_number_t = 0; task_threads(mach_task_self_, &l, &n); if let l { vm_deallocate(mach_task_self_, vm_address_t(UInt(bitPattern: l)), vm_size_t(n) * vm_size_t(MemoryLayout<thread_t>.stride)) }; return Int(n) }
        rob { d.klik(.x) }; czas(0.3); let przedtem = watkow(); weak var ostatnia: MiniAplikacja?
        for nr in 10..<30 { ap("co(1, () => {}); widok = () => [{ wielki: 'x' }]", nr); czas(0.03); ostatnia = d.widget as? MiniAplikacja; d.przyjmij(["t": "aplikacja", "nr": nr, "zamknij": true]) }
        try wymagaj(d.zywe.isEmpty && d.widget == nil, "Zamknięte aplikacje zostały: \(d.zywe.count)."); czas(0.4)
        try wymagaj(ostatnia == nil && watkow() < przedtem + 8, "Po zamkniętych aplikacjach zostały wątki: \(przedtem) i \(watkow()).")
    }
    do { // tablica pisana linijkami
        let (d, mow, czas, poszlo) = nowa()
        func ostatni(_ t: String) -> [String: Any]? { poszlo().last { $0["t"] as? String == t } }
        func pole(_ napis: String) throws -> CGRect { guard let g = d.widget?.guziki.first(where: { $0.napis == napis }) else { throw Blad("Na tablicy nie ma „\(napis)”: \(d.widget?.guziki.map(\.napis) ?? []).") }; return g.pole }
        func klik(_ napis: String) throws { let p = try pole(napis); d.rusz(p.midX, p.midY + d.dy); d.wcisnij(); d.pusc() }
        func dodaj(_ t: Double, _ k: [[String: Any]]) { mow(t, ["t": "tablica", "nr": 7, "dodaj": [k]]) }
        var opis: String { (d.widget?.opis ?? "").replacingOccurrences(of: "\u{00A0}", with: " ") }
        mow(0.1, ["t": "slyszy", "tekst": "Podziel rachunek"]); mow(0.5, ["t": "widget", "nr": 7, "rodzaj": "tablica", "tytul": "Rachunek", "pisze": true]); dodaj(0.6, [["zmienna": "kwota", "wartosc": 148]]); czas(0.8)
        try wymagaj(d.widget == nil && d.naWierzchu == .mysli, "Tablica bez niczego do pokazania nie zasłania myślenia.")
        dodaj(0.9, [["liczba": "{kwota * 1.1 / osoby} zł", "opis": "na osobę"]]); czas(1)
        try wymagaj(d.naWierzchu == .widget && !opis.contains("…") && ostatni("tablica_blad") == nil, "Pierwszy widoczny wiersz otwiera tablicę, a brakująca zmienna to jeszcze nie błąd: \(opis).")
        dodaj(1.1, [["suwak": "osoby", "od": 2, "do": 10, "krok": 1, "wartosc": 4, "nazwa": "Osoby"]]); dodaj(1.2, [["przyciski": [["napis": "Prześlij Ani", "polecenie": "Wyślij Ani {kwota * 1.1 / osoby:2} zł"], ["napis": "Zaokrąglij", "akcja": "kwota = Math.ceil(kwota / 10) * 10"]]]])
        dodaj(1.3, [["tekst": "Razem {razem} zł"]]); czas(1.5); try wymagaj(ostatni("tablica_blad") == nil && d.widget?.pisze != nil, "Dopóki Sowa pisze, błędów się nie zgłasza.")
        mow(1.6, ["t": "tablica", "nr": 7, "gotowe": true]); czas(2.6)
        try wymagaj(opis.contains("40,70 zł") && opis.contains("Razem … zł") && d.widget?.pisze == nil, "Kwota ma mieć grosze, a niepoliczony wzór wielokropek: \(opis).")
        try wymagaj(ostatni("tablica_blad")?["wzor"] as? String == "razem" && poszlo().filter { $0["t"] as? String == "tablica_blad" }.count == 1, "Nieznana zmienna ma dojść do Sowy raz: \(ostatni("tablica_blad") ?? [:]).")
        mow(2.7, ["t": "tablica", "nr": 7, "wiersz": ["i": 4, "klocki": [["tekst": "Razem {kwota * 1.1} zł"]]]]); czas(3.4); try wymagaj(opis.contains("Razem 162,80 zł"), "Poprawiony wiersz: \(opis).")
        d.klik(.widget(1), zywa: false); try wymagaj(ostatni("widget") == nil, "Tablica wyklikała polecenie bez człowieka.")
        let tor = try pole("Osoby"), ile = poszlo().count
        d.rusz(tor.midX, tor.midY + d.dy); d.wcisnij(); for i in 0...20 { d.rusz(tor.midX + (tor.width / 2 - 17) * CGFloat(i) / 20, tor.midY + d.dy); czas(3.4 + 0.02 * Double(i)) }
        try wymagaj(opis.contains("16,28 zł") && poszlo().count == ile, "Wynik idzie za palcem, a Sowa dowiaduje się dopiero na koniec: \(opis)."); d.pusc()
        try wymagaj((ostatni("tablica_stan")?["stan"] as? [String: Any])?["osoby"] as? Double == 10, "Nastawiona wartość nie doszła: \(ostatni("tablica_stan") ?? [:])."); czas(4.4)
        try klik("Prześlij Ani"); try wymagaj((ostatni("widget")?["polecenie"] as? String)?.replacingOccurrences(of: "\u{00A0}", with: " ") == "Wyślij Ani 16,28 zł" && ostatni("widget")?["nr"] as? Int == 7, "Polecenie z przycisku ma policzone wzory: \(ostatni("widget") ?? [:]).")
        try klik("Zaokrąglij"); czas(5.4); try wymagaj(opis.contains("Razem 165 zł"), "Przycisk z akcją liczy na miejscu: \(opis).")
        d.rusz(0, 900); mow(5.5, ["t": "tablica", "nr": 7, "ustaw": ["osoby": 5]]); czas(7); try wymagaj(opis.contains("33 zł"), "Sowa może przestawić zmienną: \(opis)."); try wymagaj(!d.rusza, "Gotowa tablica nic nie kosztuje: \(d.coRusza ?? "").")
        // Zmiana w miejscu: inny układ, te same zmienne, a stare wiersze stoją, dopóki nie ma nowych.
        mow(7.1, ["t": "slyszy", "tekst": "Dodaj napiwek"]); mow(7.2, ["t": "tablica", "nr": 7, "wiersze": [[["zmienna": "kwota", "wartosc": 148]], [["liczba": "{kwota * (1 + napiwek / 100) / osoby} zł", "opis": "na osobę"]]], "pisze": true]); czas(7.4)
        try wymagaj(d.stopka == nil && opis.contains("Osoby") && d.widget != nil, "Stara reszta tablicy stoi, aż przyjdą nowe wiersze: \(opis).")
        dodaj(7.5, [["suwak": "osoby", "od": 2, "do": 10, "krok": 1, "wartosc": 4, "nazwa": "Osoby"]]); dodaj(7.6, [["wybor": "napiwek", "opcje": [0, 10, 20], "wartosc": 10, "nazwa": "Napiwek"]]); mow(7.7, ["t": "tablica", "nr": 7, "gotowe": true]); czas(8.8)
        try wymagaj(opis.contains("33 zł") && opis.contains("Osoby: 5") && opis.contains("Napiwek: 10") && !opis.contains("Prześlij"), "Po zmianie zostaje to, co nastawiono (5 osób, 150 zł), a stare przyciski znikają: \(opis).")
        mow(9, ["t": "widget", "nr": 8, "rodzaj": "minutnik", "tytul": "Herbata", "sekundy": 200.0]); czas(10); try wymagaj(d.widget is Tablica && d.zywe.count == 1 && d.zywe[0].uj.x > 0.9, "Minutnik obok świeżej tablicy idzie prosto do ucha.")
        mow(10.1, ["t": "widget", "nr": 9, "rodzaj": "tablica", "tytul": "Zakupy", "wiersze": [[["pierscien": "{zrobione / wszystkie}", "opis": "{zrobione} z {wszystkie}"]], [["pozycja": "Mleko", "z": true]], [["pozycja": "Chleb"]]]]); czas(11.4); try wymagaj(opis.contains("1 z 2"), "Pierścień liczy odhaczone: \(opis).")
        try klik("Chleb"); czas(12); try wymagaj(opis.contains("2 z 2") && ostatni("tablica_stan")?["odhaczone"] as? [String] == ["Mleko", "Chleb"] && (ostatni("tablica_stan")?["zostaje"] as? [String])?.isEmpty == true, "Odhaczenie: \(ostatni("tablica_stan") ?? [:]).")
        let przed = Date(); mow(12.1, ["t": "widget", "nr": 10, "rodzaj": "tablica", "wiersze": [[["tekst": "{(() => { for (;;) {} })()}"]], [["tekst": "{1 / 0} i {brak} i {'a' + 1}"]]]]); czas(12.4)
        try wymagaj(Date().timeIntervalSince(przed) < 2.5 && poszlo().filter { $0["t"] as? String == "tablica_blad" && $0["nr"] as? Int == 10 }.count == 3, "Zapętlony wzór ma się przerwać, a każdy błąd dojść do Sowy.")
        mow(13, ["t": "widget", "nr": 11, "rodzaj": "tablica", "wiersze": (0..<40).map { [["pozycja": "Pozycja \($0)"]] }]); czas(14); try wymagaj(d.plyn.cel < 560 && (ostatni("tablica_blad")?["blad"] as? String ?? "").contains("Nie zmieściły się"), "Za długa tablica kończy się nad dołem ekranu i mówi, ile obcięła: \(d.plyn.cel).")
        for (r, w) in [("lista", ["pozycje": [["t": "mleko"]]]), ("wykres", ["punkty": [["x": "a", "y": 1.0], ["x": "b", "y": 2.0]]]), ("karta", ["wiersze": [["liczba": "42", "opis": "sztuki"]], "przyciski": [["napis": "Dobrze"]]])] as [(String, [String: Any])] {
            mow(15, ["t": "widget", "nr": 12, "rodzaj": r].merging(w) { $1 }); czas(15.8); try wymagaj((d.widget as? Tablica)?.pusta == false, "Dawny widget „\(r)” ma się rysować jako tablica.")
        }
        try klik("Dobrze"); try wymagaj(ostatni("widget")?["napis"] as? String == "Dobrze" && ostatni("widget")?["polecenie"] == nil, "Przycisk karty mówi to co dawniej: \(ostatni("widget") ?? [:]).")
        mow(16, ["t": "widget", "nr": 13, "rodzaj": "tablica", "wiersze": [[["przyciski": [["napis": "Kopiuj", "polecenie": "kopiuj: Ala\t12\u{200F}"]]]]]]); czas(16.8)
        try klik("Kopiuj"); try wymagaj(ostatni("widget")?["polecenie"] as? String == "kopiuj: Ala\t12\u{200F}", "Kopiuje się dokładnie to, co Sowa napisała, także odstęp między komórkami arkusza: \(ostatni("widget") ?? [:]).")
    }
    do { // co się nie mieści w linii, idzie w dół, a dopisane trafia do swoich
        let (d, mow, czas, poszlo) = nowa()
        func kafel(_ s: String) -> Kafel { (d.widget as! Tablica).klocki.kafle.first { $0.klucz.hasPrefix(s) }! }
        func namalowane() -> [String] {
            let c = CGContext(data: nil, width: 900, height: 600, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
            let z = Zapis(); Pedzel.zapis = z; defer { Pedzel.zapis = nil }; d.rysuj(c, cien: false); return z.napisy.map(\.t)
        }
        mow(0.1, ["t": "widget", "nr": 1, "rodzaj": "tablica", "tytul": "Wyjazd", "wiersze": [
            [["liczba": "1240 zł", "opis": "za osobę z noclegami, paliwem i winietą"], ["liczba": "3 dni", "opis": "od piątku"]],
            [["nazwa": "Hałas", "wartosc": "szczekanie, bywa bardzo uciążliwe"], ["nazwa": "Czas", "wartosc": "2 h"]],
            [["licznik": "os", "nazwa": "Ile osób jedzie z nami, licząc dzieci i Olę z Markiem", "od": 1, "do": 9, "krok": 1, "wartosc": 4]],
            [["przelacznik": "p", "nazwa": "Przypomnij mi dzień wcześniej o spakowaniu dokumentów", "wartosc": true]]]]); czas(2)
        let slowa = namalowane()
        try wymagaj(!slowa.contains { $0.contains("…") } && slowa.joined(separator: " ").contains("uciążliwe") && slowa.joined(separator: " ").contains("Markiem"), "Na tablicy nic się nie ucina: \(slowa).")
        try wymagaj(kafel("liczba#0").y.x == kafel("liczba#1").y.x && kafel("liczba#0").h > kafel("liczba#1").h, "Liczby obok siebie stoją w jednej linii.")
        try wymagaj(kafel("para Hałas").y.x == kafel("para Czas").y.x && slowa.joined(separator: " ").contains("2 h") && kafel("para Czas").h > 36, "W porównaniu obie strony układają się tak samo.")
        let g = d.widget!.guziki.filter { $0.napis.contains("Olę") }; try wymagaj(g.count == 2 && abs(g[0].pole.midY - (kafel("licznik os").y.x + kafel("licznik os").h / 2)) < 0.6, "Przyciski licznika stoją na środku swojej nazwy.")
        d.rusz(g[1].pole.midX, g[1].pole.midY + d.dy); d.wcisnij(); d.pusc(); try wymagaj((poszlo().last { $0["t"] as? String == "tablica_stan" }?["stan"] as? [String: Any])?["os"] as? Double == 5, "I dalej działają.")
        d.rusz(0, 900); mow(3, ["t": "widget", "nr": 2, "rodzaj": "tablica", "tytul": "Zakupy", "pisze": true, "wiersze": [[["pozycja": "Chleb", "z": false]], [["uwaga": "Jutro sklepy są zamknięte"]]]]); mow(3.1, ["t": "tablica", "nr": 2, "gotowe": true])
        mow(4, ["t": "tablica", "nr": 2, "dodaj": [[["pozycja": "Jajka", "z": false]]]]); mow(4.1, ["t": "tablica", "nr": 2, "dodaj": [[["pozycja": "Masło", "z": false]]]]); mow(4.2, ["t": "tablica", "nr": 2, "gotowe": true])
        mow(5, ["t": "tablica", "nr": 2, "dodaj": [[["uwaga": "Apteka"]], [["pozycja": "Plastry", "z": false]]]]); mow(5.1, ["t": "tablica", "nr": 2, "wiersz": ["i": 2, "klocki": [["pozycja": "Dziesięć jajek", "z": false]]]]); mow(5.2, ["t": "tablica", "nr": 2, "gotowe": true]); czas(6.5)
        try wymagaj(d.widget!.opis.replacingOccurrences(of: "\u{00A0}", with: " ").hasSuffix("Chleb. Dziesięć jajek. Masło. Jutro sklepy są zamknięte. Apteka. Plastry"), "Dopisane rzeczy stają przy swojej liście, a nowa grupa zostaje razem: \(d.widget!.opis).")
    }
    do { // zmiana w miejscu: rusza się tylko to, co inne
        let (d, mow, czas, _) = nowa()
        var kafle: [Kafel] { (d.widget as! Tablica).klocki.kafle }
        func poz(_ s: String) -> [[String: Any]] { [["pozycja": s, "z": false]] }
        func dodaj(_ t: Double, _ s: String) { mow(t, ["t": "tablica", "nr": 1, "dodaj": [poz(s)]]) }
        func nazwy() -> [String] { kafle.map { if case .pozycja(let s, _, _) = $0.k { return s.replacingOccurrences(of: "\u{00A0}", with: " ") }; return "?" } }
        mow(0.1, ["t": "widget", "nr": 1, "rodzaj": "tablica", "tytul": "Dzień", "wiersze": [poz("17:00 Obiad"), poz("19:00 Basen"), poz("22:00 Sen")]]); czas(1.5); let basen = kafle[1]
        mow(2, ["t": "tablica", "nr": 1, "wiersze": [], "pisze": true]); dodaj(2.1, "17:00 Obiad"); dodaj(2.2, "20:00 Basen"); czas(2.3)
        try wymagaj(kafle[1] === basen && nazwy() == ["17:00 Obiad", "20:00 Basen", "22:00 Sen"], "Poprawiony wiersz zmienia się w miejscu: \(nazwy()).")
        dodaj(2.4, "22:00 Sen"); mow(2.5, ["t": "tablica", "nr": 1, "gotowe": true]); mow(3, ["t": "tablica", "nr": 1, "wiersze": [], "pisze": true]); dodaj(3.1, "22:00 Sen"); dodaj(3.2, "17:00 Obiad"); czas(3.3)
        try wymagaj(nazwy() == ["17:00 Obiad", "20:00 Basen", "22:00 Sen"], "Przestawiana lista stoi, dopóki Sowa nie skończy: \(nazwy()).")
        mow(3.4, ["t": "tablica", "nr": 1, "gotowe": true]); czas(5); try wymagaj(nazwy() == ["22:00 Sen", "17:00 Obiad"] && !d.rusza, "Potem przestawia się raz: \(nazwy()).")
        // W zdaniu tak samo: zmienia się liczba, a nie cały wiersz.
        func namalowane() -> [Zapis.Napis] {
            let c = CGContext(data: nil, width: 900, height: 600, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
            let z = Zapis(); Pedzel.zapis = z; defer { Pedzel.zapis = nil }; d.rysuj(c, cien: false); return z.napisy
        }
        func jest(_ s: String) -> Zapis.Napis? { namalowane().first { $0.t == s } }
        mow(5.1, ["t": "widget", "nr": 3, "rodzaj": "tablica", "tytul": "", "wiersze": [[["zmienna": "s", "wartosc": 99]], [["tekst": "Przeczytane {s} stron książki"]]]]); czas(5.5); let slowo = jest("Przeczytane")!, dalej = jest("stron")!
        mow(5.5, ["t": "tablica", "nr": 3, "ustaw": ["s": 100]]); czas(5.55)
        try wymagaj(jest("Przeczytane")!.pole == slowo.pole && jest("Przeczytane")!.a == slowo.a && (jest("99")?.a ?? 0) < 0.7 && (jest("100")?.a ?? 0) < 0.3, "W zdaniu gaśnie tylko stara liczba.")
        czas(5.95); try wymagaj(jest("99") == nil && jest("100")!.a == slowo.a && jest("stron")!.pole.minX > dalej.pole.minX + 5, "Nowa staje na jej miejscu, a reszta zdania się odsuwa.")
        for i in 1...12 { mow(5.95 + 0.03 * Double(i), ["t": "tablica", "nr": 3, "ustaw": ["s": 100 + i]]); czas(5.96 + 0.03 * Double(i)); if i > 4 { try wymagaj(jest("\(100 + i)")!.a == slowo.a && jest("Przeczytane")!.a == slowo.a, "Liczba pod palcem zmienia się od razu: \(100 + i).") } }
        func wykres(_ n: Int) -> [[String: Any]] { [["wykres": (1...n).map { ["x": "\($0).", "y": Double($0 * 3)] }, "jednostka": "osób"]] }
        mow(6, ["t": "widget", "nr": 2, "rodzaj": "tablica", "tytul": "", "wiersze": [wykres(4)]]); czas(8); let linia = kafle[0]
        mow(8, ["t": "tablica", "nr": 2, "wiersze": [wykres(5)]]); czas(10); try wymagaj(kafle[0] === linia && d.widget!.opis.contains("5.: 15") && !d.rusza, "Dopisany punkt dosuwa resztę wykresu: \(d.coRusza ?? "").")
        mow(10, ["t": "tablica", "nr": 2, "wiersze": [wykres(3)]]); czas(12); try wymagaj(kafle[0] !== linia && !d.rusza, "Skrócony wykres rysuje się od nowa: \(d.coRusza ?? "").")
    }
    do { // przepis i minutnik: przepis zostaje na oczach, a co go na chwilę zasłoni, oddaje mu miejsce
        let (d, mow, czas, poszlo) = nowa()
        func ostatni(_ t: String) -> [String: Any]? { poszlo().last { $0["t"] as? String == t } }
        func minutnik(_ t: Double, _ nr: Int, _ s: Double) { mow(t, ["t": "widget", "nr": nr, "rodzaj": "minutnik", "tytul": "Makaron", "sekundy": s, "schowana": true]) }
        mow(0.1, ["t": "widget", "nr": 7, "rodzaj": "tablica", "tytul": "Pesto", "wiersze": [[["pozycja": "Ugotuj makaron", "z": false]], [["pozycja": "Wymieszaj", "z": false]]]]); minutnik(0.5, 8, 3); czas(4.2)
        try wymagaj(d.widget is Tablica && d.stopka == .odp && d.odp?.tekst.replacingOccurrences(of: "\u{00A0}", with: " ") == "Makaron: gotowe." && ostatni("minutnik")?["pod"] as? Int == 7, "Koniec minutnika ma stanąć pod przepisem: \(ostatni("minutnik") ?? [:]).")
        czas(18); try wymagaj(d.widget is Tablica && d.stopka == nil && !d.rusza, "Po chwili zostaje sam przepis: \(d.coRusza ?? "").")
        minutnik(18.5, 9, 200); czas(19.5); d.klik(.zywy(0)); czas(20.2)
        try wymagaj(d.widget is Minutnik && ostatni("schowaj") == nil, "Zajrzenie do minutnika nie zamyka przepisu.")
        d.klik(.x); czas(21); try wymagaj(d.widget is Tablica && ostatni("schowaj")?["nr"] as? Int == 9 && d.zywe.count == 1, "Zamknięty minutnik wraca do ucha i oddaje miejsce przepisowi.")
        mow(22, ["t": "slyszy", "tekst": "Dopisz bazylię i puść muzykę"]); mow(22.4, ["t": "tablica", "nr": 7, "dodaj": [[["pozycja": "Bazylia", "z": false]]]]); mow(22.7, ["t": "dziala", "tekst": "Otwieram Spotify"]); czas(23.2)
        try wymagaj(d.widget is Tablica && d.stopka == .robi && d.widget!.opis.contains("Bazylia"), "Lista, do której właśnie coś dopisano, nie znika przy pierwszej akcji.")
        mow(24, ["t": "spoczynek"]); mow(25, ["t": "slyszy", "tekst": "Otwórz pocztę"]); mow(25.5, ["t": "dziala", "tekst": "Otwieram Pocztę"]); czas(26)
        try wymagaj(d.widget == nil && ostatni("schowaj")?["nr"] as? Int == 7, "Polecenie o czym innym zdejmuje listę, która zasłania ekran: \(ostatni("schowaj") ?? [:]).")
        try wymagaj(Uklad("Taniej wyjdzie **pociąg** niż auto, ale **auto**, choć droższe.")!.tekst.replacingOccurrences(of: "\u{00A0}", with: " ") == "Taniej wyjdzie pociąg niż auto, ale auto, choć droższe.", "Czytnik ekranu skleja słowa przy wyróżnieniu.")
    }
    do { // krótka odpowiedź pod widgetem, który właśnie ktoś zamyka
        let (d, mow, czas, _) = nowa()
        func minutnik(_ t: Double, _ nr: Int) { mow(t, ["t": "widget", "nr": nr, "rodzaj": "minutnik", "tytul": "Herbata", "sekundy": 300]) }
        minutnik(0.1, 1); mow(1, ["t": "odpowiedz", "tekst": "O **17:42** z peronu 3."]); czas(2); try wymagaj(d.stopka == .odp, "Krótka odpowiedź ma stanąć pod minutnikiem.")
        d.klik(.x); czas(2.2); try wymagaj(d.naWierzchu == .odp, "Odpowiedź, której nikt nie zdążył przeczytać, zostaje po zamknięciu widgetu.")
        try wymagaj(d.swieciOd > 0.9, "Jej wyróżnienie, które już świeci, nie zapala się od nowa: \(d.swieciOd).")
        czas(6); try wymagaj(d.naWierzchu == nil, "A gdy minie jej czas, schodzi.")
        minutnik(7, 2); mow(8, ["t": "odpowiedz", "tekst": "O **17:42** z peronu 3."]); czas(10.6); try wymagaj(d.stopka == .odp, "Odpowiedź ma jeszcze stać pod minutnikiem.")
        d.klik(.x); try wymagaj(d.naWierzchu == nil && d.faza == nil, "Przeczytana odpowiedź schodzi razem z widgetem, zamiast wyjść na wierzch na pół sekundy: \(String(describing: d.naWierzchu)).")
        mow(20, ["t": "widget", "nr": 3, "rodzaj": "aplikacja", "kod": "co(9, () => {}); za(2, () => pokaz()); widok = () => [{ wielki: 'gotowe' }]", "schowana": true])
        mow(20.4, ["t": "odpowiedz", "tekst": "Masz **trzy** spotkania."]); czas(21.9); let swiecilo = d.swieciOd; try wymagaj(d.naWierzchu == .odp && swiecilo > 1, "Odpowiedź ma stać na wierzchu."); czas(22.6); try wymagaj(d.stopka == .odp && d.swieciOd > swiecilo, "Odpowiedź, która zeszła pod widget, też nie zapala się od nowa: \(d.swieciOd) po \(swiecilo).")
        mow(30, ["t": "odpowiedz", "tekst": "Masz dziś **trzy** spotkania."]); czas(30.1); try wymagaj(d.swieciOd < 0.1, "Nowa odpowiedź zaczyna od zgaszonych słów.")
    }
    do { // plik: notch czeka na kartę z pełnym brzuchem, zamiast zwinąć się i otworzyć od nowa
        let (d, mow, czas, _) = nowa()
        d.wlecze = true; d.rusz(0, 60); czas(1); d.upusc(nil); mow(1.1, ["t": "widget", "nr": 1, "rodzaj": "plik", "tytul": "umowa.pdf", "czynnosci": ["Streść"]])
        var najnizej = CGFloat.infinity; for i in 0...120 { czas(1.1 + Double(i) / 120); najnizej = min(najnizej, d.plyn.h.x) }
        try wymagaj(d.widget is KartaPliku && najnizej > 110, "Karta ma wyrosnąć z dzioba: najniżej \(najnizej).")
    }
    do { // sen i podgląd agenta
        let (d, mow, czas, _) = nowa()
        d.rusz(0, 10); czas(0.8); d.rusz(d.guz[0].x + 20, 40); d.wcisnij(); d.pusc(); czas(2)
        try wymagaj(!d.mikrofon.wl && d.pow[0].x > 0.97 && d.pow[1].x > 0.97, "Wyciszona śpi obojgiem oczu.")
        d.rusz(0, 900); czas(5)
        try wymagaj(d.widacOczy && !d.rusza && d.pobudka == nil, "Śpiąca Sowa zostaje przy notchu i nic nie kosztuje.")
        d.rusz(0, 10); czas(6); try wymagaj(d.pow[1].x < 0.7 && d.pow[0].x > 0.97, "Najechana zerka jednym okiem.")
        mow(6, ["t": "mikrofon", "wyciszony": false, "nr": 0]); try wymagaj(!d.mikrofon.wl, "Spóźnione potwierdzenie cofnęło nowsze kliknięcie.")
        d.rusz(0, 900); mow(8, ["t": "mikrofon", "wyciszony": false]); czas(10); try wymagaj(d.mikrofon.wl && !d.widacOczy && d.pow[0].x < 0.02, "Obudzona i niepilnowana znika w notchu.")
        mow(10, ["t": "agenci", "numery": [1]]); mow(10, ["t": "podglad", "agenci": [agent()]]); czas(11.5)
        try wymagaj(d.naWierzchu == .podglad && d.podglad!.wyszlo(0, Double(d.T)) > 0.95, "Oko agenta nie wyszło z notcha.")
        mow(11.5, ["t": "slyszy", "tekst": "Ile mu zostało?"]); czas(12.2); try wymagaj(d.podglad!.wyszlo(0, Double(d.T)) < 0.05, "Polecenie zasłania podgląd.")
        mow(12.5, ["t": "spoczynek"]); czas(14); try wymagaj(d.naWierzchu == .podglad, "Podgląd wraca po odpowiedzi.")
        d.rusz(100, 100); czas(14.3); try wymagaj(d.naWierzchu == nil && d.ustepuje, "Podgląd ustępuje kursorowi."); d.rusz(0, 900); czas(15.4); try wymagaj(d.naWierzchu == .podglad, "Podgląd wraca, gdy kursor odejdzie.")
        mow(16, ["t": "podglad", "agenci": [[String: Any]]()]); mow(16, ["t": "agenci", "numery": [Int]()]); czas(20); try wymagaj(d.podglad == nil && !d.rusza, "Pusta lista chowa podgląd.")
        Spr.spokojnie = true; defer { Spr.spokojnie = false }
        mow(20, ["t": "odpowiedz", "tekst": "Tak."]); czas(20.02); try wymagaj(d.plyn.w(0) == d.plyn.cel, "Ograniczenie ruchu: wyspa od razu na miejscu.")
    }
    for n in [Dzwiek.stuk, .klik, .otworz, .wyplyw, .zamknij, .swiatlo, .ptaszek, .pamiec, .cofnij, .leci, .gul, .pytanie, .huhu] {
        let s = Synteza.probki(n, 2), szczyt = s.map(abs).max()!
        try wymagaj(szczyt > 0.05 && szczyt < 0.95 && s.allSatisfy(\.isFinite) && abs(s.last!) < 0.01, "Dźwięk \(n.rawValue) trzeszczy albo go nie słychać: \(szczyt).")
    }

    print("OK, \(licznik) testów. Pióro, oczy agentów, słowa, notch i widgety.")
}

// Tryby bez okien kończą się przed pierwszym odwołaniem do NSApplication i NSScreen.
let argumenty = CommandLine.arguments
if ProcessInfo.processInfo.environment["SPOKOJNIE"] != nil { Spr.spokojnie = true } // film i przegląd z ograniczonym ruchem
if argumenty.contains(where: { $0.hasPrefix("--") }) { Zdjecie.odRazu = true } // próby i filmy liczą każdą klatkę same, więc nie czekają na drugi wątek
do {
    switch argumenty.dropFirst().first {
    case "--sprawdz":
        Jezyk.teraz = "pl" // sprawdza polskie napisy; pozostałe języki ma testy/t_jezyk_notch.py
        try MainActor.assumeIsolated { try sprawdz() }
        exit(0)
    case "--obraz":
        guard argumenty.count >= 5 else { throw Blad("Użycie: ./wyspa --obraz plik.png tlo.png '<json znaków>' [skala]") }
        try obraz(argumenty[2], tlo: argumenty[3], json: argumenty[4], skala: argumenty.count > 5 ? CGFloat(Double(argumenty[5]) ?? 1) : 1)
        exit(0)
    case "--uklad": // odpowiedzi ze stdin, po jednej w wierszu (\n w tekście jako znak); na wyjściu wiersze i czas na wyspie
        while let l = readLine() {
            guard let u = Uklad(l.replacingOccurrences(of: "\\n", with: "\n")) else { print("{}"); continue }
            let wiersze = u.wiersze.map { $0.map(\.t).joined() }, w: [String: Any] = ["wiersze": wiersze, "trwa": Czytanie(wiersze, od: 0).trwa, "szer": Double(u.W), "wys": Double(u.H)]
            print(String(decoding: try JSONSerialization.data(withJSONObject: w, options: [.sortedKeys, .withoutEscapingSlashes]), as: UTF8.self))
        }
        exit(0)
    case "--bez-okna": // sam notch, bez okna, dźwięku i klawiatury: próby Pythona rozmawiają z prawdziwym programem, a na ekranie nie ma nic
        MainActor.assumeIsolated { bezOkna() }
        RunLoop.main.run()
        exit(0)
    case "--przeglad": // ta sama scena co w filmie, ale zamiast obrazków lista miejsc, w których coś na siebie nachodzi, wyskakuje albo skacze
        guard argumenty.count >= 4, let doKonca = Double(argumenty[3]), let scena = try? JSONSerialization.jsonObject(with: Data(argumenty[2].utf8)) as? [[String: Any]] else {
            throw Blad("Użycie: ./wyspa --przeglad '<json sceny>' sekundy")
        }
        let usterki = MainActor.assumeIsolated { przeglad(scena, doKonca: doKonca) }
        print(usterki.isEmpty ? "czysto" : usterki.joined(separator: "\n"))
        exit(0)
    case "--film":
        guard argumenty.count >= 6, let doKonca = Double(argumenty[4]), let fps = Double(argumenty[5]) else {
            throw Blad("Użycie: ./wyspa --film katalog '<json sceny>' sekundy klatki_na_sekundę [szerokość wysokość]")
        }
        let ekran = argumenty.count > 7 ? CGSize(width: Double(argumenty[6]) ?? 900, height: Double(argumenty[7]) ?? 420) : CGSize(width: 900, height: 420)
        let ms = try MainActor.assumeIsolated { try film(argumenty[2], json: argumenty[3], doKonca: doKonca, fps: fps, ekran: ekran) } * 1000
        print(String(format: "rysowanie: %.2f ms na klatkę", ms))
        exit(0)
    default: break
    }
} catch {
    FileHandle.standardError.write(Data("Błąd: \(error.localizedDescription)\n".utf8))
    exit(1)
}

let app = NSApplication.shared
app.setActivationPolicy(.accessory)

guard let ekran = Rysownik.dom(NSScreen.screens) else {
    FileHandle.standardError.write(Data("Brak ekranu dla wyspy.\n".utf8))
    exit(1)
}
let rysownik = MainActor.assumeIsolated { rozgrzej(); return Rysownik(ekran: ekran, ekrany: NSScreen.screens) }

Thread.detachNewThread {
    while let linia = readLine(strippingNewline: true) {
        guard let dane = linia.data(using: .utf8), let w = try? JSONSerialization.jsonObject(with: dane) as? [String: Any] else { continue }
        DispatchQueue.main.async { rysownik.przyjmij(w) }
    }
    DispatchQueue.main.async { NSApp.terminate(nil) }
}

app.run()
