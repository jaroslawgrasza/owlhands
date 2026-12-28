// Notch jest dziuplą Sowy, a jej myśli to świetliki. Latają, gdy myśli. Siadają przy krokach, gdy działa, i krążą w miejscu, gdy nad krokiem
// się zastanawia. Wpadają jej w oko, gdy coś zapamiętuje. Obiegają przycisk, dopóki da się cofnąć. Każdy agent w tle to jeden świetlik w uchu
// notcha, a minutnik to księżyc. Gdzie światło nic nie znaczy, tam go nie ma.
//
// Ten plik wie, co się dzieje i gdzie co ma być. Rysuje obraz.swift, a okna i mysz są w okno.swift. Środek układu leży na środku górnej
// krawędzi ekranu, y idzie w dół. Wymiary są dla notcha o wysokości 32; przy wyższym wszystko pod nim schodzi o różnicę (dy).
//
// Trzy zasady, których pilnuje sprawdzian: stare schodzi, zanim wejdzie nowe (zmien), to, co zostaje, przesuwa się zamiast znikać, a brzeg
// wyspy nigdy nie tnie liter.

import AppKit

struct Przelacznik {
    var wl: Bool
    private(set) var nr = 0 // które to kliknięcie: spóźnione potwierdzenie starszego nie cofa nowszego
    init(_ wl: Bool) { self.wl = wl }
    mutating func kliknij() { nr += 1; wl.toggle() }
    mutating func potwierdz(_ stan: Bool, _ n: Int?) { if n == nil || n == nr { wl = stan } }
}

enum Rzecz: Equatable {
    case guz(Int)               // skrzydła: 0 mikrofon, 1 kamera, 2 rozmowa, 3 ustawienia albo iks
    case suwak(Int), przel(Int), jezyk(Int), plan(Int), planX(Int), agent(Int), agentX(Int), zywy(Int), zywyX(Int)
    case x, mik                 // małe przyciski w prawym uchu, gdy wyspa jest zajęta
    case xs                     // iks w stopce pod widgetem: przerywa pracę, a widget zostaje
    case widget(Int), nie, tak, cofnij
}

struct Suwak {
    let klucz: String, nazwa: String, stopni: Int?
    var opis: (F) -> String, liczy: (F) -> Double = { Double($0) }, poszlo: Double?
    var v: Spr, roz = Spr(0, 0.26, 0.6), guma = Spr(0, 0.32, 0.62), strona: Spr
    var zegar: F = -1, od: F = 9, stopien = -1
    var stoi: Bool { v.stoi && guma.stoi && roz.stoi && strona.stoi }
    init(_ klucz: String, _ nazwa: String, _ v: F, _ stopni: Int? = nil, _ opis: @escaping (F) -> String) {
        self.klucz = klucz; self.nazwa = nazwa; self.stopni = stopni; self.opis = opis
        self.v = Spr(v, 0.30, 0.82); strona = Spr(v > 0.62 ? 1 : 0, 0.22, 1)
    }

    mutating func chwyc() { zegar = -1; stopien = -1 }
    // Palec stoi w miejscu x. Zwraca true, gdy gałka wskoczyła na następny stopień albo dobiła do końca: wtedy słychać ciche stuknięcie.
    mutating func ciagnij(_ x: F, _ tor: CGRect) -> Bool {
        let u = (x - tor.minX - tor.height / 2) / (tor.width - tor.height), e = u < 0 ? u : u > 1 ? u - 1 : 0, w = ogr(u)
        var stuk = false
        if let stopni { // lgnie do najbliższego stopnia i przeskakuje
            let n = F(stopni - 1), f = w * n, k = f.rounded(), r = f - k
            let znak: F = r < 0 ? -1 : 1, lgnie = F(Foundation.pow(Double(abs(r) * 2), 2.4))   // typy wprost, bo Swift z Xcode 16 ich tu nie zgadnie
            v.cel = (k + znak * 0.5 * lgnie) / n
            if stopien >= 0, Int(k) != stopien { roz.v += 9; stuk = true }
            stopien = Int(k)
        } else {
            let k = w <= 0 ? 0 : w >= 1 ? 2 : 1
            v.cel = w
            if stopien >= 0, k != stopien, k != 1 { roz.v += 6; stuk = true }
            stopien = k
        }
        v.o = 0.09; v.t = 1; od = 0
        guma.cel = (e < 0 ? -1 : 1) * 13 * (1 - exp(-abs(e) * 9))
        return stuk
    }
    mutating func pusc() {
        guma.cel = 0; v.o = 0.30; v.t = 0.72; od = 0
        if let stopni { let n = F(stopni - 1); v.cel = (v.cel * n).rounded() / n }
    }
    mutating func krok(_ d: F, trzymany: Bool, naj: Bool) {
        v.krok(d); guma.krok(d); od += d
        roz.cel = trzymany ? 1 : naj ? 0.35 : 0; roz.krok(d)
        strona.cel = v.x > 0.60 ? 1 : 0; strona.krok(d)
    }
}
struct Przel {
    let klucz: String, nazwa: String
    var wl = true, p = Spr(0, 0.30, 1), w = Spr(0, Tempo.nacisk), n = Spr(0, Tempo.palec)
    var stoi: Bool { p.stoi && w.stoi && n.stoi }
    mutating func na(_ nowy: Bool) { wl = nowy; p.cel = nowy ? 0 : 1 }
    mutating func krok(_ d: F, naj: Bool, wcis: Bool) { p.krok(d); w.cel = wcis ? 1 : 0; w.krok(d); n.cel = naj ? 1 : 0; n.krok(d) }
}
struct Zaplanowane { let nr: Int; var kiedy: String, co: String, y: Spr, a = Spr(1, Tempo.wchodzi), j: Spr, n = Spr(0, Tempo.palec), nie = false }

// Jeden krok pracy: co robi, a pod spodem co dokładnie w tej chwili klika.
struct Rzad {
    var t: Podmiana, pod = Podmiana("")
    var y = Spr(0, Tempo.ruch), a = Spr(1, Tempo.wchodzi), j = Spr(0.5, Tempo.ruch), pt = Spr(0, 0.32, 1), pa = Spr(0, Tempo.wchodzi)
    init(_ t: String) { self.t = Podmiana(t) }
}

struct Pracownik { // agent w tle
    let nr: Int
    var nazwa = "", krok = Podmiana(tr("Zaczyna pracę")), etapow = 0, etap = 0, stan = "pracuje", odchodzi = false, wRzedzie = false
    var x = Spr(0, 0.46, 0.84), y = Spr(16, 0.46, 0.84), j = Spr(0, 0.3, 1), bl = Spr(0, 0.22, 1), pt = Spr(0, 0.32, 1), n = Spr(0, Tempo.palec)
    var wy = Spr(0, Tempo.ruch), a = Spr(1, Tempo.schodzi) // wiersz pod skrzydłami
    mutating func blysnij() { bl.v = 78 * (1 - ogr(bl.x)) } // najjaśniej jest po 0,035 s, a nie od razu w następnej klatce
}

// Coś, co Sowa właśnie zrobiła i co da się odwrócić. Zapamiętanie też: światło czeka na przycisku, zanim wpadnie jej w oko.
struct Cofka {
    enum Etap { case czeka, cofa, mija }
    let nr: Int, tekst: String, pamiec: Bool, guzik: String, ile: F
    var potem = ""              // co napisać po cofnięciu
    var etap = Etap.czeka, minelo: F = 0, od: F = 0, po: F = 0, stoi: F = 0, polknela = false
    var u = Spr(0, 0.10, 1), a = Spr(0, Tempo.wchodzi), gz = Spr(0, 0.30, 0.84), lj = Spr(0, 0.24, 1), n = Spr(0, Tempo.palec), wc = Spr(0, Tempo.nacisk)
    var w: F { szer(guzik, 14) + 32 }
    static let przed = tr("Zapamiętuję:") + " "
    let wiersze: [String]       // najwyżej dwa, obok przycisku
    var H: F { wiersze.count > 1 ? 58 : 38 }

    init(nr: Int, tekst: String, pamiec: Bool, guzik: String, ile: F, potem: String) {
        let guzik = Napisy.skroc(guzik, do: 140, Zlozony.pismo(14, .medium)), potem = Napisy.skroc(potem, do: Dziupla.pracaW - 44, Zlozony.pismo(15, .medium))
        self.nr = nr; self.tekst = tekst; self.pamiec = pamiec; self.guzik = guzik; self.ile = ile; self.potem = potem
        let kol = Dziupla.pracaW - 44 - szer(guzik, 14) - 32 - 18, font = Napisy.pismo(15, .medium)
        var w: [String] = [], t = ""
        for s in ((pamiec ? Self.przed : "") + tekst).split(separator: " ").map({ Napisy.szer(String($0), font) > kol ? Napisy.skroc(String($0), do: kol, font) : String($0) }) {
            let dalej = t.isEmpty ? s : t + " " + s
            if w.isEmpty, !t.isEmpty, Napisy.szer(dalej, font) > kol { w.append(t); t = s } else { t = dalej }
        }
        w.append(Napisy.skroc(t, do: kol, font))
        wiersze = w
    }
}

struct Polykany {
    let ikona: CGImage?
    var x: Spr, y: Spr
    var s = Spr(1, 0.20, 1), od: F = 0, polkniety = false
    init(ikona: CGImage?, x: Spr, y: Spr) { self.ikona = ikona; self.x = x; self.y = y }
}

// Usłyszane słowo. Rozpoznawanie potrafi poprawić coś w środku zdania: słowa za tym miejscem dojeżdżają wtedy na nowe, zamiast przeskoczyć.
// Każde pamięta dwa miejsca: w wierszu na wyspie i na taśmie w stopce pod widgetem.
struct Slowo {
    static let kreska = szer(String(Jezyk.cudzyslow.otwiera), 15, .regular), gasnie: F = 0.09
    let t: String, czyste: String, klucz: String, rzad: Int, szeroko: F // t: tak jak stoi na wyspie, z cudzysłowem na końcu; czyste: tak jak padło
    private(set) var x: Jazda, xt: Jazda                                 // miejsce w wierszu i na taśmie
    var od: F = 0, a: F = 1
    private(set) var cel: F, celT: F, rusza: F = 0                       // na nowe miejsce jedzie dopiero, gdy zrobi się puste
    private var dawne: (t: String, czyste: String, od: F)?               // „no...” zamiast „no” staje dopiero w luce, którą zrobią mu sąsiedzi

    init(_ t: String, _ czyste: String, rzad: Int, x: F, xt: F) {
        self.t = t; self.czyste = czyste; self.rzad = rzad; cel = x; celT = xt
        klucz = Self.klucz(czyste); szeroko = szer(t + " ", 15, .regular)
        self.x = Jazda(x, 0.24); self.xt = Jazda(xt, 0.24)
    }
    static func klucz(_ t: String) -> String { t.lowercased().filter { $0.isLetter || $0.isNumber } }
    func brakuje(_ naTasmie: Bool) -> F { naTasmie ? celT - xt.x : cel - x.x }
    mutating func przenies(z s: Slowo, naTasmie: Bool, kiedy: F, obokGinie: Bool, _ T: F) {
        od = s.od; rusza = max(kiedy, 0.001)
        if naTasmie { xt = s.xt } else { x = s.x }
        let q = s.napis
        if q.t != t, s.od < T, !Spr.spokojnie, szeroko > szer(q.t + " ", 15, .regular) + 0.5 { dawne = (q.t, q.czyste, max(obokGinie ? kiedy : T, s.dawne?.od ?? 0)) }
    }
    func podobne(_ s: Slowo) -> Bool { klucz.prefix(2) == s.klucz.prefix(2) }
    var napis: (t: String, czyste: String) { dawne.map { ($0.t, $0.czyste) } ?? (t, czyste) }
    var czeka: Bool { dawne != nil }
    mutating func pokaz(miejsce: F, _ T: F) { if let d = dawne, T >= d.od, miejsce >= szeroko - 1.5 { dawne = nil } }
    // Gasnąc, jedzie dalej razem z sąsiadami, którzy już ruszyli: inaczej wjechaliby na nie. W nową drogę już nie rusza.
    mutating func zgasnij(_ T: F) { a = wejscie(T - od, 0.20); od = T; rusza = 0 }
    // Nowe słowo dojeżdża o te parę punktów razem z tym, za którym staje.
    mutating func jedzZa(_ s: Slowo, naTasmie: Bool) {
        let o = s.brakuje(naTasmie); guard abs(o) < 6.5, !Spr.spokojnie else { return }
        if naTasmie { xt.obok(-o) } else { x.obok(-o) }
        rusza = max(s.rusza, 0.001)
    }
    mutating func krok(_ d: F, _ T: F) {
        if rusza > 0, T >= rusza || Spr.spokojnie { rusza = 0; x.cel = cel; xt.cel = celT }
        x.krok(d); xt.krok(d)
    }

    // Dla każdego nowego słowa numer starego, którym było. Najpierw najdłuższy wspólny ciąg, a między jego słowami pary po kolei: tam rozpoznawanie poprawiło słowo.
    static func dopasuj(_ a: [Slowo], _ b: [Slowo]) -> (skad: [Int?], takie: [Bool], podobnych: Int) {
        var skad = [Int?](repeating: nil, count: b.count), takie = [Bool](repeating: false, count: b.count), p = 0
        while p < min(a.count, b.count), a[p].klucz == b[p].klucz { skad[p] = p; takie[p] = true; p += 1 }
        let n = a.count - p, m = b.count - p
        if n > 0, m > 0 {
            var w = [[Int]](repeating: [Int](repeating: 0, count: m + 1), count: n + 1)
            for i in stride(from: n - 1, through: 0, by: -1) { for j in stride(from: m - 1, through: 0, by: -1) { w[i][j] = a[p + i].klucz == b[p + j].klucz ? w[i + 1][j + 1] + 1 : max(w[i + 1][j], w[i][j + 1]) } }
            var i = 0, j = 0, i0 = 0, j0 = 0
            func luka(_ i1: Int, _ j1: Int) { for k in 0..<min(i1 - i0, j1 - j0) { skad[p + j0 + k] = p + i0 + k } }
            while i < n, j < m {
                if a[p + i].klucz == b[p + j].klucz { luka(i, j); skad[p + j] = p + i; takie[p + j] = true; i += 1; j += 1; i0 = i; j0 = j }
                else if w[i + 1][j] >= w[i][j + 1] { i += 1 } else { j += 1 }
            }
            luka(n, m)
        }
        let podobnych = b.indices.filter { j in takie[j] || skad[j].map { i in a[i].klucz.count > 1 && a[i].klucz.prefix(2) == b[j].klucz.prefix(2) } == true }.count
        return (skad, takie, podobnych)
    }
}

final class Dziupla {
    enum Faza { case slychac, mysli, robi, plan, odp, pyta, przerwane, widget, podglad }
    // Co dokładnie stoi na wyspie. Druga odpowiedź z rzędu to inna treść niż pierwsza, choć faza jest ta sama: ona też wchodzi dopiero po tamtej.
    enum Tresc: Equatable { case nic, slowa(Int), praca(Int), odp(Int), pyta(Int), decyzja(Int), przerwane(Int), widget(Int), podglad, skrzydla, panel }

    static let pracaW: F = 446, L: F = -223 + 22, R: F = 223 - 22, gy: F = 16, gh: F = 46
    static let tor = CGRect(x: -133, y: 0, width: 376, height: 30), przelY: F = 326, jezykY: F = 372, planY: F = 423, planH: F = 36
    static func rzad(_ i: Int) -> F { 106 + 43 * F(i) }
    // Przełączniki stoją w jednym rzędzie od brzegu do brzegu suwaków. Każdy jest tak szeroki, jak jego nazwa, a to, co zostaje, dzielą po równo.
    static let nazwyPrzel = [tr("Uczy się"), tr("Wieści z sesji"), tr("Dźwięki"), tr("Widzi ekran")]
    private static let polaPrzel: [(x: F, w: F)] = {
        let nazwy = nazwyPrzel.map { szer($0, 14) }, zapas = (486 - 8 * F(nazwy.count - 1) - nazwy.reduce(0, +)) / F(nazwy.count)
        var x: F = -243
        return nazwy.map { n in defer { x += n + zapas + 8 }; return (x, n + zapas) }
    }()
    static func przelX(_ i: Int) -> F { polaPrzel[i].x }
    static func przelW(_ i: Int) -> F { polaPrzel[i].w }
    static let jezykW: F = 162 // trzy równe miejsca na jednej płytce, od brzegu do brzegu
    static func jezykX(_ i: Int) -> F { -243 + jezykW * F(i) }
    static func suwX(_ v: F) -> F { tor.minX + tor.height / 2 + v * (tor.width - tor.height) }
    static func wierszX(_ i: Int) -> F { 97 + 45 * F(i) } // agenci i minutniki pod skrzydłami

    private(set) var notch: CGSize, poza: F, dy: F
    private(set) var guz: [(x: F, w: F)]
    var maNotch = true // bez notcha schowana Sowa nie zajmuje ekranu: nie łapie kursora i nie otwiera pod nim skrzydeł
    var skrzW: F { 526 + 2 * poza }
    var uchoY: F { 16 - dy / 2 }

    // ---- na zewnątrz ----
    var wyslij: ([String: Any]) -> Void = { _ in }
    var gra: (Dzwiek, Int, Double) -> Void = { _, _, _ in }
    var stuknij: () -> Void = {}
    var obudz: () -> Void = {}
    var guzik: (Guzik) -> Void = { _ in }

    // ---- co się dzieje ----
    var T: F = 0
    var mikrofon = Przelacznik(true), kamera = Przelacznik(false), rozmowa = Przelacznik(false)
    var slucha = false, poziom: F = 0, glosSowy: F = 0, dlon: CGPoint?, punktX: F?
    var faza: Faza?, zwinO: F?
    var uslyszane = "", naZywo = false, wierszeMowy: [String] = [], slowa: [Slowo] = [], ginace: [Slowo] = [], tasmy: F = 0, zdanieOd: F = 0, pierwszy = Spr(0, 0.32, 0.9), mowaNr = 0
    var cytat = "", akcja = "", namysl = false, akcjaOd: F = 0
    // Krok zrobiony, zanim zdanie się skończyło („Otwórz Safari i…”). Stoi pod słowami, które wciąż dochodzą, tam, gdzie zaraz stanie praca, więc po zdaniu nie rusza się z miejsca.
    private(set) var robione = Podmiana(""), maRobione = false, aRobione = Spr(0, Tempo.wchodzi), yRobione = Spr(73, Tempo.ruch), krokStoi = false
    private(set) var krokPrzechodzi = false // właśnie bierze go praca: nie trafia na obrazek ze słowami, które schodzą
    // Gdy zdanie z dwóch wierszy maleje w jeden, krok podjeżdża za nim dopiero po słowach, które stały mu na drodze. Krawędź rusza razem z nim.
    private var krokCzeka: Bool { krokStoi && !cytatStoi && od <= zwloka }
    var rz: [Rzad] = [], krok = 0, maPlan = false, planOd: F = 0, dolRz: F = 49, zwiniety = Spr(0, 0.42, 0.92), koniecPlanu = false, pracaNr = 0
    // Zwinięty plan w uchu notcha: kropka za zrobiony krok, kółko za ten, który trwa. Następne kroki świecą obok same.
    struct ZnakPlanu { var zrobiony: F, teraz: F, swieci: F }
    private(set) var znaki: [ZnakPlanu] = [], aZnaki = Spr(0, Tempo.wchodzi)
    var sw: [Swietlik] = [], patrz = 0, zmiana: F = 0, mysliOd: F = 0, czekaPisze: F = 9
    var odp: Uklad?, czytanie: Czytanie?, odpNr = 0
    private(set) var swieciOd: F = 0 // ile odpowiedź już widać, na wierzchu albo pod widgetem: jej wyróżnienie zapala się raz, nawet gdy zmieni miejsce
    // Odpowiedź, która dochodzi w trakcie czytania. Pierwsze zdanie widać od razu, na jego końcu świeci światło, a reszta staje za nim wiersz po wierszu.
    private(set) var pisana = false, zegary: [F] = [], wierszyStopki = Spr(0, Tempo.rosnie)
    private var odrzucona = "", pisaneDo: CGPoint?
    var pyt: Uklad?, dymek: [String] = [], dymekLeci = false, podpis = "", zgoda: Int?, zgodaOd: F = 0, pytOd: F = 0, pytanieNr = 0
    var widget: Widget?, widgetOd: F = 0, widgetNr = 0
    var stary = false, zasloniety = false // widget był tu przed ostatnim poleceniem; aplikacja ustąpiła pracy na ekranie i wróci
    // Minutniki i mini aplikacje: po schowaniu żyją dalej, ze swoim znakiem w uchu notcha. Zabrany znak gaśnie, zanim zniknie.
    var zywe: [ZywyWidget] = [] { didSet { gasnace += oldValue.filter { q in q !== widget && !q.naLiscie && q.uj.x > 0.06 && !zywe.contains { $0 === q } && !gasnace.contains { $0 === q } } } }
    private(set) var gasnace: [ZywyWidget] = []
    var cofki: [Cofka] = [], cofkaOd: F = 0
    var agenci: [Pracownik] = [], podglad: Podglad?, ustepuje = false, obokOd: F = 9
    var plik: Polykany?, wlecze = false
    var pozaWyspa = false       // oko lata po ekranie jako kursor Sowy

    // ---- co schodzi, a co wchodzi ----
    var schodzi: [Zejscie] = [], od: F = 9, zwloka: F = 0            // od: ile treść już stoi; zwloka: ile czeka, aż zejdzie poprzednia
    var odStopki: F = 9, zwlokaStopki: F = 0
    private(set) var cytatStoi = false       // usłyszane zdanie nie zeszło, tylko maleje w cytat
    private var bylo = Tresc.nic, byloWStopce = Tresc.nic, zmienia = false

    // ---- ustawienia ----
    var suwaki: [Suwak] = [
        Suwak("sluch", tr("Słuch"), 0.66) { $0 < 0.25 ? tr("tylko głośno") : $0 < 0.5 ? tr("zwykły głos") : $0 < 0.8 ? tr("cichy głos") : tr("nawet szept") },
        Suwak("cierpliwosc", tr("Cierpliwość"), 0.28) { ulamek(Double(0.5 + 2.5 * $0)) + " s" },
        Suwak("namysl", tr("Namysł"), 0.25, 5) { [tr("szybko"), tr("normalnie"), tr("dłużej"), tr("długo"), tr("najdłużej")][Int(($0 * 4).rounded())] },
        Suwak("pytania", tr("Ostrożność"), 1 / 3, 4) { [tr("tryb auto"), tr("pyta przy ryzyku"), tr("pyta przy zmianach"), tr("pyta zawsze")][Int(($0 * 3).rounded())] },
        Suwak("glos", tr("Głos"), 1) { "\(Int(($0 * 100).rounded()))%" }]
    var przelaczniki = [Przel(klucz: "uczy", nazwa: nazwyPrzel[0]), Przel(klucz: "wiesci", nazwa: nazwyPrzel[1]), Przel(klucz: "dzwieki", nazwa: nazwyPrzel[2]),
                        Przel(klucz: "widzi", nazwa: nazwyPrzel[3], wl: false, p: Spr(1, 0.30, 1))]
    var jezyki = Jezyk.nazwy.map { let mowi = $0.kod == Jezyk.teraz; return Przel(klucz: $0.kod, nazwa: $0.nazwa, wl: mowi, p: Spr(mowi ? 0 : 1, 0.30, 1)) }
    var plany: [Zaplanowane] = []

    // ---- skrzydła, panel, mysz ----
    var skrz = false, panel = false, laska: F = 0, czeka: F = 0, pozaOd: F = 0, swiezo = false
    var mysz = CGPoint(x: -900, y: 900), jest = false, wcis = false, trzymana: Rzecz?, trzymaSuwak = -1
    private(set) var klikaCzlowiek = false
    private var nacisnalCzlowiek = false, przedChwytem: F = 0
    private var luzPo: F = 0 // po iksie skrzydła nie otwierają się od razu pod tym samym kursorem

    // ---- ruch ----
    var W: Spr, plyn: Plyn, widac = Spr(0, 0.12, 1)
    private var tempoWyspy = Tempo.rosnie
    var ox = Spr(0, Tempo.ruch), oy = Spr(15, 0.32, 0.88), os = Spr(1, 0.36, 0.84), wUchu = Spr(0, 0.38, 0.92), odBrzegu = Spr(34, Tempo.ruch), wx = Spr(0, 0.20, 0.92), wy = Spr(0, 0.20, 0.92)
    var obr = Spr(0, 0.34, 0.70), zr = Spr(1, 0.30, 0.55), pow = [Spr(0, 0.34, 1), Spr(0, 0.34, 1)], dz = Spr(0, 0.13, 0.8), pyta = Spr(0, 0.3, 1), ot = Spr(1, 0.28, 0.8), paszcza = Spr(1, 0.26, 0.7)
    var roz = Spr(0, Tempo.rosnie), aGuz = (0..<4).map { _ in Spr(0, Tempo.wchodzi) }, naj = (0..<4).map { _ in Spr(0, Tempo.palec) }, wc = (0..<4).map { _ in Spr(0, Tempo.nacisk) }
    var iks = Spr(0, 0.36, 0.84), glos = Spr(0.72, 0.12, 0.9), okoK = Spr(1, 0.32, 1), pod = Spr(0, 0.25, 1), podT = ""
    var cyt = Spr(0, Tempo.ruch), aPod = Spr(0, Tempo.wchodzi), aPaski = Spr(0, 0.2, 1), jasnoSlow = Spr(1, 0.30, 1)
    var tasma = Jazda(0, 0.26), mglaTasmy = Spr(0, Tempo.palec), robiTeraz = Podmiana("")   // stopka pod widgetem: zdanie przesuwa się jak taśma, a przy pracy stoi to, co teraz
    var maleX = Spr(0, 0.28, 0.86), maleM = Spr(0, 0.28, 0.86), najX = Spr(0, Tempo.palec), najM = Spr(0, Tempo.palec), nTak = Spr(0, Tempo.palec), nNie = Spr(0, Tempo.palec), wcTak = Spr(0, Tempo.nacisk), wcNie = Spr(0, Tempo.nacisk)
    var maleXS = Spr(0, 0.28, 0.86), najXS = Spr(0, Tempo.palec), gdzieXS = CGPoint.zero, odsun = Spr(0, 0.22, 1)
    var przewin = Spr(0, 0.22, 1)
    var mrug: F = 9, nast: F = 2.2, blask: F = 0
    private(set) var pobudka: F?   // kiedy zegar ma się obudzić, choć nic się nie rusza

    // Brzeg i jego rogi, takie jak w tej klatce.
    var dol: F { plyn.h.x - dy }
    var rog: F { Ksztalt.rog(dol) }
    var otwarcie: F { gladko((dol - 32) / 70) }

    init(notch: CGSize) {
        self.notch = notch
        (poza, dy, guz) = Self.miejsca(notch)
        W = Spr(notch.width, Tempo.rosnie); plyn = Plyn(notch.height)
    }
    private static func miejsca(_ n: CGSize) -> (F, F, [(x: F, w: F)]) {
        let poza = max(0, n.width / 2 - 95)
        return (poza, n.height - 32, [(-251 - poza, 46), (-199 - poza, 46), (-147 - poza, 46), (101 + poza, 150)])
    }
    // Inna rozdzielczość albo inny ekran: notch ma teraz inny rozmiar w punktach. Zmienia się tylko miejsce, a minutniki, mini aplikacje i to, co widać, idą dalej.
    // Obraz i tak na chwilę gaśnie, więc wszystko staje od razu na nowym miejscu, bez jazdy przez pół ekranu.
    func zmienNotch(_ n: CGSize) {
        guard n != notch else { return }
        notch = n; (poza, dy, guz) = Self.miejsca(n); schodzi = []
        guard T > 0 else { W.skok(n.width); plyn = Plyn(n.height); return }
        let spokojnie = Spr.spokojnie
        Spr.spokojnie = true; for _ in 0..<12 { tik(1 / 240) }; Spr.spokojnie = spokojnie
        obudz()
    }

    // ---------- wiadomości od Sowy ----------

    // „Tak” ma się dopowiedzieć: praca, która rusza w tej samej chwili, czeka, aż światło doleci na swoje miejsce.
    private var potem: [[String: Any]] = []
    private static let czekaNaZgode: Set<String> = ["plan", "dziala", "odpowiedz", "spoczynek"], fazy = czekaNaZgode.union(["slychac", "slyszy", "pyta", "przerwane"])
    static let lotDymka: F = 0.34
    private var dopowiada: Bool { !nadrabia && faza == .pyta && zgoda != nil && zgodaOd < (zgoda == 0 ? 0.6 : 0.26) }
    private var nadrabia = false
    private func nadrob() { let zalegle = potem; potem = []; nadrabia = true; defer { nadrabia = false }; for w in zalegle { przyjmij(w) } }

    func przyjmij(_ surowa: [String: Any]) {
        defer { obudz() }
        let w = Napisy.oczyszczona(surowa)
        let t = w["t"] as? String ?? "", nr = w["nr"] as? Int, tekst = w["tekst"] as? String ?? ""
        if dopowiada, Self.czekaNaZgode.contains(t) { potem.append(w); return }
        if !potem.isEmpty, Self.fazy.contains(t) { nadrob() } // coś ważniejszego: najpierw to, co przyszło wcześniej
        func tak(_ k: String) -> Bool { w[k] as? Bool ?? false }
        switch t {
        case "mikrofon": let spala = !mikrofon.wl; mikrofon.potwierdz(!tak("wyciszony"), nr); if spala != !mikrofon.wl { mrug = 9 }; return
        case "kamera": kamera.potwierdz(tak("patrzy"), nr); if !kamera.wl { dlon = nil }; return
        case "rozmowa":
            rozmowa.potwierdz(tak("trwa"), nr)
            if !rozmowa.wl { glosSowy = 0; if faza == nil { slucha = false } }
            return
        case "dziob": glosSowy = ogr(F(w["v"] as? Double ?? 0)); return
        case "dlon": dlon = (w["x"] as? Double).flatMap { x in (w["y"] as? Double).map { CGPoint(x: x, y: $0) } }; return
        case "poziom": poziom = ogr(F(w["v"] as? Double ?? 0)); return
        case "ustawienia": wezUstawienia(w); return
        case "panel": if !panel { klik(.guz(3), zywa: false) }; return // z ikony na pasku menu
        case "agenci": wezAgentow(w); return
        case "podglad":
            let lista = w["agenci"] as? [[String: Any]] ?? []
            guard podglad != nil || !lista.isEmpty else { return }
            let wez = { [self] in if podglad == nil { podglad = Podglad() }; podglad?.przyjmij(lista, Double(T)) }
            if maCofke { zmien(wez) } else { wez() }
            return
        case "cofnij":
            let q = Cofka(nr: nr ?? 0, tekst: sierotki(tekst), pamiec: tak("pamiec"), guzik: w["przycisk"] as? String ?? (tak("pamiec") ? tr("Nie zapamiętuj") : tr("Cofnij")),
                          ile: F(w["ile"] as? Double ?? 5), potem: sierotki(w["potem"] as? String ?? ""))
            if skrz, !panel, !zajeta { zmien { cofki.append(q); skrz = false } } else { cofki.append(q) } // zajmuje miejsce listy agentów, więc ona najpierw schodzi
            return
        case "widget": wezWidget(w); return
        case "tablica": wezWiersze(w, nr); return
        case "aplikacja": // rozmowa z tą, która już żyje
            guard let a = (zywe + [widget as? ZywyWidget].compactMap { $0 }).first(where: { $0.nr == nr && $0 is MiniAplikacja }) as? MiniAplikacja else { return }
            if let d = w["dane"] { a.dostan(d, self) }
            if tak("zamknij") { zmien { zywe.removeAll { $0 === a }; if widget === a { widget = nil }; a.zamknij(self) } } else if tak("pokaz"), widget !== a { zmien { pokazWidget(a) } }
            return
        case "zgoda": if faza == .pyta, zgoda == nil { rozstrzygnij(tak("tak")) }; return // padła głosem albo kciukiem: ten sam ruch co po kliknięciu
        case "schowaj": zmien { podSpodem = nil; if widget != nil { odlozWidget() } else if faza == .odp { spocznij() } }; return
        case "koniec": NSApp.terminate(nil); return
        case "slucha": if faza == nil { slucha = true }; return
        case "cisza":
            // Odgłos w trakcie pracy: wracamy do planu, zamiast zwijać wyspę i gubić, gdzie jesteśmy.
            zmien { if naZywo, trwaPraca { naZywo = false; wejdz(maPlan ? .plan : .robi) } else if faza == .slychac || faza == nil { spocznij() } }
            return
        default: break
        }
        guard Self.fazy.contains(t) else { return }
        // Kto schował początek odpowiedzi, ten schował ją całą: reszta nie otwiera wyspy drugi raz.
        if t != "odpowiedz" { odrzucona = "" } else if !odrzucona.isEmpty, tekst.hasPrefix(odrzucona) { if !tak("dalej") { odrzucona = "" }; return }
        zwinO = nil
        switch t {
        case "slychac":
            let nowe = !naZywo
            if nowe || faza != .slychac { zmien { if nowe { zacznijMowe() }; naZywo = true; wejdz(.slychac) } }
            mow(tekst); zwinO = T + 6 // gdyby koniec zdania nigdy nie przyszedł
            let robi = Napisy.akcja(w["robi"] as? String ?? "")
            if !robi.isEmpty { if maRobione { robione.na(robi) } else { robione = Podmiana(robi); yRobione.skok(73 + wierszyPod) } } // bez dźwięku: mikrofon właśnie słucha
            maRobione = !robi.isEmpty
        case "slyszy":
            let nowe = !naZywo, dopisek = tak("dopisek") && trwaPraca, robi = maRobione && !nowe && !dopisek ? robione : nil
            naZywo = naZywo && robi == nil; if robi != nil { mow(tekst) } // całe zdanie staje, zanim zmaleje w cytat nad krokiem
            krokPrzechodzi = robi != nil; defer { krokPrzechodzi = false }
            zmien {
                if nowe { zacznijMowe() }
                naZywo = false
                if !dopisek { rz = []; maPlan = false; krok = 0; akcja = ""; stary = widget != nil }
                // Praca już ruszyła, więc namysł nie otwiera się od nowa: światło krąży przy kroku, który jest zrobiony, i czeka na następny.
                if let robi { zrob(robi.t); rz[0].t = robi; rz[0].y = yRobione; namysl = true; wejdz(.robi) } else { wejdz(.mysli) }
            }
            if robi == nil { mow(tekst) }
        case "plan":
            let wez = { [self] in
                wezPlan((w["kroki"] as? [String] ?? []).filter { !$0.isEmpty }, w["krok"] as? Int ?? 0)
                if maPlan, !naZywo, faza != .pyta { wejdz(.plan) }
            }
            // Następny krok rozwiniętego planu: rusza się tylko światło. Zwinięty pokazuje jeden krok, więc tam następny wchodzi za poprzednim.
            if maPlan, faza == .plan, zwiniety.x < 0.5 { wez() } else { let bylo = krok; zmien { wez(); if maPlan, krok != bylo { pracaNr += 1 } } }
        case "dziala":
            naZywo = false
            punktX = (w["x"] as? Double).map { F($0) }
            if tak("mysli") || tekst.hasPrefix(tr("Zastanawiam się")) {
                if pisana { zwinO = T + 30; return } // światło na końcu odpowiedzi już mówi, że Sowa myśli dalej
                if faza == nil, widget != nil, !panel, !stary { return }
                zmien { if rz.isEmpty { wejdz(.mysli) } else { namysl = true; wejdz(maPlan ? .plan : .robi) } }
            } else {
                let robi = { [self] in ustapPracy(); zrob(Napisy.akcja(tekst)); wejdz(maPlan ? .plan : .robi) }
                // Następna akcja tej samej pracy nie zmienia treści, tylko słowa przy świetle: szkoda na nią obrazka.
                if trwaPraca, faza == .robi || faza == .plan, !(stary && widget != nil && !zasloniety) { robi() } else { zmien(robi) }
            }
        case "odpowiedz":
            var tytul = sierotki((w["tytul"] as? String ?? "").trimmingCharacters(in: .whitespacesAndNewlines)), tekst = tekst
            if Uklad.akapity(tekst).isEmpty { // same odstępy albo sam tytuł: pusta wyspa nic nie mówi
                guard !tytul.isEmpty else { zmien { spocznij() }; break }
                tekst = tytul; tytul = ""
            }
            func wiersze(_ u: Uklad) -> [String] { u.wiersze.map { $0.map(\.t).joined() } }
            // Ciąg dalszy tego, co ktoś już czyta: słowa na wyspie ani drgną. Gdy z wiersza pod widgetem robi się cała odpowiedź, wchodzi na wierzch jak nowa.
            if pisana, !tak("dlugie"), tytul.isEmpty, let u = odp?.dopisz(tekst), stopka == nil || u.wiersze.count <= 2 {
                zegary += [F](repeating: Spr.spokojnie ? 9 : 0, count: (u.wiersze.joined().map(\.partia).max() ?? 0) - zegary.count)
                odp = u; wierszyStopki.cel = F(u.wiersze.count - 1); czytanie = czytanie?.dalej(wiersze(u), teraz: Double(T))
            } else {
                zmien {
                    naZywo = false; punktX = nil; odpNr += 1; zegary = []; swieciOd = 0
                    odp = Uklad(tekst, dlugi: tak("dlugie"), tytul: tytul); przewin.skok(0); wierszyStopki.skok(F((odp?.wiersze.count ?? 1) - 1))
                    czytanie = odp.map { Czytanie(wiersze($0), od: Double(T)) }
                    if maPlan { if krok == rz.count - 1 { gra(.ptaszek, 1, 0) } }
                    koniecPlanu = true; wejdz(.odp)
                }
            }
            pisana = tak("dalej")
            // Póki Sowa pisze dalej, początek nie znika. Zapas liczy się tylko wtedy, gdyby reszta nigdy nie przyszła.
            zwinO = odp?.zostaje == true ? nil : (czytanie.map { F($0.od + $0.trwa) } ?? T + 3) + (pisana ? 20 : 0)
        case "pyta":
            zmien {
                naZywo = false; pytanieNr += 1; zgoda = nil; pytOd = 0; dymekLeci = false
                dymek = Napisy.dymek(w["dymek"] as? String ?? "")
                pyt = Uklad(dymek.isEmpty ? tekst : w["krotko"] as? String ?? tekst, pytanie: true)
                podpis = Napisy.skroc(w["uwaga"] as? String ?? "", do: Self.R - Self.L, Zlozony.pismo(13, .medium))
                punktX = (w["x"] as? Double).map { F($0) }
                wejdz(.pyta)
            }
            gra(.pytanie, 0, 0.3)
        case "przerwane": zmien { odpNr += 1; naZywo = false; rz = []; maPlan = false; punktX = nil; wejdz(.przerwane) }; zwinO = T + 1.6
        case "spoczynek": zmien { spocznij() }
        default: break
        }
    }

    var trwaPraca: Bool { !rz.isEmpty && !koniecPlanu }

    func spocznij() {
        faza = nil; naZywo = false; slucha = false; poziom = 0; zwinO = nil; punktX = nil; namysl = false; zasloniety = false; pisana = false; zegary = []
        rz = []; maPlan = false; koniecPlanu = false; mrug = min(mrug, 9)
    }

    private func wejdz(_ f: Faza) {
        slucha = false
        guard f != faza else { return }
        faza = f
        if f == .mysli { mysliOd = 0 }
        if f != .odp { koniecPlanu = false; pisana = false; zegary = [] }
    }

    // Każda zmiana tego, co widać, idzie tędy. Najpierw powstaje obrazek starej treści, potem zmienia się stan, a nowa treść wchodzi,
    // gdy obrazek prawie zgasł. Dzięki temu nic nie znika w jednej klatce i nic nie leży na sobie.
    func zmien(_ rob: () -> Void) {
        if zmienia { rob(); return }
        zmienia = true; defer { zmienia = false }
        let a = tresc, b = trescStopki, cofka = maCofke
        // Praca, która już stoi, zmienia tylko słowa przy swoim świetle: to robi Podmiana.
        let podCofka = cofki.first.map { $0.a.x > 0.5 } == true ? goraCofki - 2 : F.infinity
        let zdjecie = Spr.spokojnie || a == .nic || a == .podglad ? nil : migawka(.wszystko), zdjecieStopki = Spr.spokojnie || b == .nic ? nil : migawka(.stopka), zdjecieCofki = Spr.spokojnie || !cofka ? nil : migawka(.cofka)
        rob()
        // Widget zszedł, a odpowiedź pod nim jest już przeczytana: schodzi razem z nim, zamiast wyjść na wierzch na pół sekundy.
        if case .odp = b, b == tresc, !pisana, czytanie?.przeczytana(Double(T)) == true { spocznij() }
        let poCofce = cofka && !maCofke
        if poCofce {
            for i in sw.indices where sw[i].y.x > podCofka { sw[i].j.skok(0) } // stało pod wierszem, który właśnie gaśnie: nie prześwieca przez jego słowa
            if let zdjecieCofki { schodzi.append(zdjecieCofki) }; odslonCofke()
        }
        if !cofka, maCofke { odslonCofke() }
        if tresc != a {
            var krokZostaje = false; let zostaly = zostajaSlowa(a, tresc)
            if case .slowa = a, case .praca = tresc { krokZostaje = maRobione && !rz.isEmpty && (zostaly || krokPrzechodzi) }
            zeszlo(a == .nic || zostaly ? nil : zdjecie, poCofce: poCofce); cytatStoi = zostaly; krokStoi = krokZostaje; if !krokZostaje { aRobione.skok(0) }
            // Zdanie, które wraca (po zgodzie albo spod zamkniętego widgetu), wchodzi jak każda treść, słowo po słowie.
            if case .slowa = tresc { ginace = []; zdanieOd = T + zwloka; for i in slowa.indices { slowa[i].od = T + zwloka + min(0.24, 0.02 * F(i)) } }
        }
        else if trescStopki != b { zeszlaStopka(b == .nic || zostajaSlowa(b, trescStopki) ? nil : zdjecieStopki) }
    }
    private func zeszlo(_ z: Zejscie?, poCofce: Bool = false) {
        if let z { schodzi.append(z) }
        cytatStoi = false; krokStoi = false; maRobione = false
        od = 0; zwloka = max(z == nil && bylo != .podglad && aPod.x < 0.1 && !poCofce ? 0.03 : Tempo.poZejsciu, jeszczeGasnie); bylo = tresc // podgląd agenta gaśnie sam, bez obrazka
        odStopki = 0; zwlokaStopki = zwloka; byloWStopce = trescStopki
        if case .widget = tresc, widgetOd == 0 { widgetOd = -zwloka } // odsłonięty z powrotem nie układa się od nowa
    }
    private func zeszlaStopka(_ z: Zejscie?) {
        if let z { schodzi.append(z) }
        odStopki = 0; zwlokaStopki = max(z == nil ? 0.05 : Tempo.poZejsciu, jeszczeGasnie); byloWStopce = trescStopki
    }
    // Druga zmiana potrafi przyjść, zanim zgaśnie obrazek z pierwszej: nowa treść czeka wtedy na ostatni z nich, a nie tylko na swój.
    private var jeszczeGasnie: F { schodzi.map { Tempo.poZejsciu - $0.od }.max() ?? 0 }
    // Usłyszane zdanie, które mieści się w jednym wierszu, nie schodzi: maleje i zostaje nad pracą jako cytat.
    private func zostajaSlowa(_ a: Tresc, _ b: Tresc) -> Bool {
        if case .slowa = a, case .praca = b { return tresc == b && !maPlan && wierszeMowy.count == 1 }
        return false
    }
    // Wyspa najpierw się rozsuwa, potem pokazuje, co ma: przy samym brzegu nigdy nie stoi pół słowa.
    var doszla: F { W.x >= W.cel || Spr.spokojnie ? 1 : gladko((W.x / W.cel - 0.88) / 0.11) }
    // Ile już weszło to, co stoi na miejscu i z kolei.
    func wchodzi(_ i: F = 0) -> F { wejscie(od - zwloka - Tempo.rzad * i) }
    func wchodziWStopce(_ i: F = 0) -> F { wejscie(odStopki - zwlokaStopki - Tempo.rzad * i) }

    private func zacznijMowe() { mowaNr += 1; slowa = []; ginace = []; wierszeMowy = []; maRobione = false }

    private func mow(_ tekst: String) {
        let czyste = Napisy.slyszane(tekst)
        // Słowo, które zaczęło wiersz, zostaje na nim, póki tylko rośnie: „o” bywa początkiem „obok”, a ono zmieściłoby się jeszcze wyżej.
        let wiersze = Napisy.wierszeMowy(czyste, naZywo: naZywo) { i in
            guard i > 0, slowa.indices.contains(i), slowa[i].rzad > slowa[i - 1].rzad else { return false }
            return Slowo.klucz(czyste[i]).hasPrefix(slowa[i].klucz) && Slowo.klucz(czyste[i - 1]).prefix(2) == slowa[i - 1].klucz.prefix(2)
        }
        var nowe: [Slowo] = [], xt: F = 0
        for (i, w) in wiersze.enumerated() {
            var x: F = 0
            for t in (i == 0 ? String(w.dropFirst()) : w).split(separator: " ").map(String.init) { // otwierający cudzysłów należy do zdania i wisi na marginesie
                let c = czyste.indices.contains(nowe.count) ? czyste[nowe.count] : t, s = Slowo(t, c, rzad: i, x: x, xt: xt)
                nowe.append(s); x += s.szeroko; xt += szer(c + " ", 15, .regular)
            }
        }
        var (skad, takie, podobnych) = Slowo.dopasuj(slowa, nowe)
        // Zupełnie inne zdanie to nie poprawka: stare schodzi w całości, a nowe wchodzi na puste miejsce.
        // Tak samo, gdy w stopce doszło albo ubyło naraz pół zdania: taśma nie przewija się wtedy przez całą szerokość.
        func przewiniete(_ t: F) -> F { max(0, t - (szerTresci - 94)) }
        if min(slowa.count, nowe.count) > 1, podobnych * 3 < min(slowa.count, nowe.count) || stopka != nil && abs(przewiniete(xt) - przewiniete(tasmy)) > 200 { zmien { zacznijMowe() }; skad = skad.map { _ in nil } }
        uslyszane = tekst; wierszeMowy = wiersze; cytat = Napisy.cytat(tekst); tasmy = xt

        // Słowo poprawione przez rozpoznawanie zostaje na miejscu, a nowe dochodzi tak, jak padło. Gdy reszta zdania musi się przesunąć,
        // najpierw gaśnie to, czego już nie ma, potem jadą te, które zostały, a na końcu wchodzą nowe.
        let start = T + max(0, (stopka == nil ? zwloka - od : zwlokaStopki - odStopki)), jest = slowa.count
        // Przez pół zdania żadne słowo nie leci: z daleka gaśnie i zapala się na nowym miejscu.
        let naTasmie = stopka != nil
        func droga(_ i: Int, _ j: Int) -> F { abs(naTasmie ? nowe[j].celT - slowa[i].celT : nowe[j].cel - slowa[i].cel) }
        func blisko(_ i: Int, _ j: Int) -> Bool { (naTasmie || slowa[i].rzad == nowe[j].rzad) && droga(i, j) < 90 }
        let jada = nowe.indices.contains { j in takie[j] && skad[j].map { blisko($0, j) && droga($0, j) > 6 } == true }
        var zostaly = Set<Int>()
        // „pobra” rośnie w „pobrać” na oczach, ale „za” nie zamienia się w „Safari”: tamto gaśnie, a to wchodzi na jego miejsce.
        for j in nowe.indices { if let i = skad[j], blisko(i, j), takie[j] || slowa[i].podobne(nowe[j]) { zostaly.insert(i) } else { skad[j] = nil } }
        for i in slowa.indices where !zostaly.contains(i) && !Spr.spokojnie { var s = slowa[i]; s.zgasnij(T); ginace.append(s) }
        let puste = max(T, (ginace.map(\.od).max() ?? -1) + 0.07) // także po słowach z poprzedniej poprawki, które jeszcze gasną
        var dopisane: F = 0
        for j in nowe.indices {
            if let i = skad[j] {
                nowe[j].przenies(z: slowa[i], naTasmie: naTasmie, kiedy: puste, obokGinie: i + 1 < jest && !zostaly.contains(i + 1), T)
            } else {
                nowe[j].od = max(start, jada ? puste + 0.10 : puste) + min(0.24, 0.04 * dopisane); dopisane += 1
                if j > 0, naTasmie || nowe[j - 1].rzad == nowe[j].rzad { let za = nowe[j - 1]; nowe[j].jedzZa(za, naTasmie: naTasmie) }
            }
        }
        slowa = nowe
        let p = F(max(0, wierszeMowy.count - 2))
        if jest == 0 { pierwszy.skok(p); zdanieOd = start } else { pierwszy.cel = p }
    }

    // Szersze słowo i całkiem nowe pokazują się, gdy te obok, które już widać, zrobią im miejsce, a nie po tylu a tylu ułamkach sekundy.
    private func wpuscSlowa(_ d: F) {
        let naTasmie = stopka != nil, wolneDo = maRobione && aRobione.x > 0.05 ? yRobione.x - 10 : maCofke ? goraCofki : dol
        func x(_ i: Int) -> F { naTasmie ? slowa[i].xt.x : slowa[i].x.x }
        func obok(_ i: Int, _ krok: Int) -> Int? {
            var j = i + krok
            while slowa.indices.contains(j), naTasmie || slowa[j].rzad == slowa[i].rzad { if slowa[j].od <= T { return j }; j += krok }
            return nil
        }
        func miejsce(_ i: Int) -> F { obok(i, 1).map { x($0) - x(i) } ?? .infinity }
        for i in slowa.indices {
            if slowa[i].czeka { slowa[i].pokaz(miejsce: miejsce(i), T); continue }
            guard slowa[i].od > T - 1.5 * d else { continue } // to już wchodzi
            let ciasno = miejsce(i) < slowa[i].szeroko - 1.5 || obok(i, -1).map { x(i) - x($0) < slowa[$0].szeroko - 1.5 } == true
            let zajete = !naTasmie && slowa[i].rzad > 0 && 47 + 20 * (F(slowa[i].rzad) - pierwszy.x) + 9 > wolneDo // następny wiersz wchodzi, gdy dojedzie, a pod nim zrobi się miejsce: ustąpi krawędź, krok albo „Cofnij”
            if ciasno || zajete { slowa[i].od = max(slowa[i].od, T + d) }
            if i > 0, slowa[i - 1].od > T - 1.5 * d { slowa[i].od = max(slowa[i].od, min(T + 0.30, slowa[i - 1].od + 0.03)) } // po kolei, tak jak padły, także gdy druga porcja dogoni pierwszą
        }
    }

    private func wezPlan(_ kroki: [String], _ nowy: Int) {
        let lista = Array(kroki.prefix(6))
        guard !lista.isEmpty else { return }
        let cel = min(max(0, nowy), lista.count - 1)
        if !maPlan || lista.count != rz.count {
            let zostaje = maPlan ? min(cel, rz.count) : 0
            if !maPlan { pracaNr += 1 }
            rz = lista.enumerated().map { i, t in
                var r = i < zostaje ? rz[i] : Rzad(t); r.t.na(t); return r
            }
            maPlan = true; planOd = 0; krok = -1; zwiniety.skok(0); namysl = false
            // Lewa myśl leci do pierwszego kroku, następna do drugiego: tory się nie krzyżują.
            sw.sort { $0.x.x < $1.x.x }
            for i in sw.indices { sw[i].b = 0; sw[i].start = false; sw[i].lata = true; sw[i].osiadl = false }
            ulozRzedy(skok: true)
            while sw.count < rz.count { sw.append(Swietlik(Self.L + 5, rz[sw.count].y.x, F(sw.count) * 1.7)) }
            for i in rz.indices { gra(.swiatlo, i, 0.14 + 0.05 * Double(i)) }
            krokOdPlanu = cel
        } else {
            for i in rz.indices { rz[i].t.na(lista[i]) } // te same kroki, inne słowa: poprawka na miejscu
            krokOdPlanu = nil
            if cel != krok { idzDo(cel) }
        }
    }
    private var krokOdPlanu: Int? // plan już jest, ale świetliki jeszcze siadają: pierwszy krok zapala się chwilę później

    private func idzDo(_ k: Int) {
        if k > 0, k > krok { gra(.ptaszek, k, 0) }
        if zwiniety.x > 0.5, sw.indices.contains(k), sw.indices.contains(krok) { sw.swapAt(k, krok) } // przy zwiniętym planie światło „teraz” nie lata, tylko błyska w miejscu
        krok = k; namysl = false; akcjaOd = 0
        for i in rz.indices {
            if i < k { rz[i].pt.cel = 1 }
            rz[i].j.cel = i == k ? 1 : 0.5
            if i != k { rz[i].pa.cel = 0 }
        }
        if sw.indices.contains(k) { sw[k].b = k > 0 ? -0.30 : 0 }
        for i in sw.indices { sw[i].lata = false }
    }

    // „Otwieram „Kalendarz”” pod krokiem „Otwieram Kalendarz” nic nie dopowiada.
    static func toSamo(_ a: String, _ b: String) -> Bool { func rdzen(_ s: String) -> String { s.lowercased().filter { $0.isLetter || $0.isNumber } }; return rdzen(a) == rdzen(b) }

    private func zrob(_ co: String) {
        akcja = co; akcjaOd = 0; namysl = false
        if maPlan {
            if let k = krokOdPlanu { krokOdPlanu = nil; if krok < 0 { idzDo(k) } }
            if krok < 0 { idzDo(0) }
            if rz.indices.contains(krok) { rz[krok].pod.na(co); rz[krok].pa.cel = Self.toSamo(co, rz[krok].t.t) ? 0 : 1; if sw.indices.contains(krok) { sw[krok].b = 0; sw[krok].lata = false } }
            return
        }
        if rz.isEmpty {
            pracaNr += 1; rz = [Rzad(co)]; krok = 0; rz[0].j.skok(1); planOd = 0
            ulozRzedy(skok: true)
            // Siada to światło, które ma najbliżej; reszta gaśnie tam, gdzie jest.
            let siada = sw.indices.filter { sw[$0].j.x > 0.05 }.min { hypot(sw[$0].x.x - Self.L, sw[$0].y.x - rz[0].y.x) < hypot(sw[$1].x.x - Self.L, sw[$1].y.x - rz[0].y.x) }
            if let siada { sw.swapAt(0, siada) } else { sw = [Swietlik(Self.L + 5, rz[0].y.x, 0.4)] }
            sw[0].b = 0; sw[0].lata = false; sw[0].start = false; sw[0].osiadl = false
        } else if rz[0].t.t != co {
            rz[0].t.na(co)
            if !sw.isEmpty { sw[0].b = 0; sw[0].lata = false } // błysk: zrobione, następne
        }
    }

    private func wezUstawienia(_ w: [String: Any]) {
        for i in suwaki.indices { if i != trzymaSuwak, let v = w[suwaki[i].klucz] as? Double { suwaki[i].v.cel = ogr(F(v)) } }
        // Oko przy „Widzi ekran” nie udaje: gdy ekran śpi, jest zablokowany albo macOS nie oddaje obrazu, jest tylko przymknięte.
        for i in przelaczniki.indices { if let v = w[przelaczniki[i].klucz] as? Bool { przelaczniki[i].wl = v; przelaczniki[i].p.cel = !v ? 1 : przelaczniki[i].klucz == "widzi" && w["patrzy"] as? Bool == false ? 0.8 : 0 } }
        if let j = w["jezyk"] as? String { wybierzJezyk(j) }
        guard let lista = w["plany"] as? [[String: Any]] else { return }
        var nowe: [Zaplanowane] = []
        for q in lista.prefix(5) {
            guard let nr = q["nr"] as? Int else { continue }
            let j = ogr(F(q["blisko"] as? Double ?? 0.3), 0.16, 1), kiedy = q["kiedy"] as? String ?? "", co = q["co"] as? String ?? ""
            if var jest = plany.first(where: { $0.nr == nr }) { jest.kiedy = kiedy; jest.co = co; jest.j.cel = j; nowe.append(jest) }
            else { var nowy = Zaplanowane(nr: nr, kiedy: kiedy, co: co, y: Spr(Self.planY + Self.planH * F(nowe.count), Tempo.ruch), j: Spr(j, 0.3, 1)); if panelWidac { nowy.a.skok(0); nowy.a.cel = 1 }; nowe.append(nowy) }
        }
        // To, czego już nie ma, schodzi tak samo jak po iksie, zamiast zniknąć w jednej klatce.
        for var q in plany where !nowe.contains(where: { $0.nr == q.nr }) && panelWidac { q.nie = true; q.a.tempo(Tempo.schodzi); q.a.cel = 0; nowe.append(q) }
        plany = nowe
    }

    // Oko otwiera się przy jednym języku naraz. Sama wyspa mówi po staremu, dopóki Owlhands nie wstanie w nowym.
    private func wybierzJezyk(_ kod: String) {
        guard jezyki.contains(where: { $0.klucz == kod }) else { return }
        for i in jezyki.indices { jezyki[i].na(jezyki[i].klucz == kod) }
    }

    private func wezAgentow(_ w: [String: Any]) {
        let numery = Array((w["numery"] as? [Int] ?? []).prefix(4)), opisy = w["opisy"] as? [[String: Any]] ?? []
        for q in agenci.indices where !numery.contains(agenci[q].nr) && agenci[q].stan == "pracuje" { // skończony błyska ostatni raz i gaśnie, a gdy na niego patrzysz, dostaje ptaszka
            agenci[q].stan = "gotowe"; agenci[q].pt.cel = 1; agenci[q].blysnij(); if !agenci[q].odchodzi { gra(.ptaszek, q, 0) }
        }
        for nr in numery where !agenci.contains(where: { $0.nr == nr }) {
            var a = Pracownik(nr: nr), i = agenci.filter { !$0.odchodzi }.count
            if i > 3 { i = 3 }
            a.x.skok(uchoX(i)); a.y.skok(uchoY); a.wy.skok(Self.wierszX(i)); a.blysnij(); if skrzWidac { a.a.skok(0); a.a.cel = 1 }
            agenci.append(a)
        }
        for o in opisy {
            guard let nr = o["numer"] as? Int, let i = agenci.firstIndex(where: { $0.nr == nr }) else { continue }
            agenci[i].nazwa = o["nazwa"] as? String ?? agenci[i].nazwa
            if let k = o["krok"] as? String, !k.isEmpty { agenci[i].krok.na(k) }
            agenci[i].etapow = min(9, o["etapow"] as? Int ?? 0); agenci[i].etap = o["etap"] as? Int ?? 0
        }
        if let kto = w["mrugnal"] as? Int, let i = agenci.firstIndex(where: { $0.nr == kto }) { agenci[i].blysnij() }
    }
    func uchoX(_ i: Int) -> F { notch.width / 2 + 17 + 15 * F(i) }
    func uchoAgenta(_ numer: Int) -> CGPoint { CGPoint(x: uchoX(agenci.firstIndex { $0.nr == numer } ?? 0), y: uchoY) }

    private func wezWidget(_ w: [String: Any]) {
        if w["rodzaj"] as? String == "aplikacja" { MiniAplikacja.uruchom(w, self) { [weak self] a in self?.wezWidget(a, w) } }
        else if let nowy = zrobWidget(w, self) { wezWidget(nowy, w) }
    }
    private func wezWidget(_ nowy: Widget, _ w: [String: Any]) {
        if let z = nowy as? ZywyWidget {
            zywe.removeAll { q in q.klucz == z.klucz && { q.zamknij(self); return true }() }
            if z.zyje { zywe.append(z) }
            if w["schowana"] as? Bool == true { return }
        }
        // Przepis i minutnik do niego przychodzą razem: przepis zostaje na wierzchu, a czas od razu mija w uchu notcha.
        if nowy is Minutnik, widget is Tablica, !stary { return }
        if let t = nowy as? Tablica, t.pusta { wDrodze = t; return } // wyspa otworzy się z pierwszym wierszem, nie na pusto
        wDrodze = nil
        pokazOdpowiedz(nowy)
    }
    private var wDrodze: Tablica?
    // Sowa pisze widget dalej albo zmienia ten, który już wisi.
    private func wezWiersze(_ w: [String: Any], _ nr: Int?) {
        guard let t = [wDrodze, odlozony as? Tablica, widget as? Tablica, podSpodem as? Tablica].compactMap({ $0 }).first(where: { $0.nr == nr }) else { return }
        t.dostan(w, self)
        if t === wDrodze { if !t.pusta { wDrodze = nil; pokazOdpowiedz(t) } else if !t.pisany { wDrodze = nil } }
        else if w["wiersze"] != nil || w["dodaj"] != nil || w["ustaw"] != nil { // obraz, który dopiero się pobrał, to jeszcze nie odpowiedź
            if t === podSpodem { zmien { odlozWidget() } }
            guard t === widget else { return }
            stary = false; if faza == .mysli || faza == .odp { zmien { spocznij() } }
        }
    }
    private func pokazOdpowiedz(_ nowy: Widget) {
        if plik != nil { odlozony = nowy; return } // najpierw przełyka, potem pokazuje
        zmien {
            pokazWidget(nowy)
            // Widget jest odpowiedzią, więc nie czeka, aż Sowa dopowie ostatnie słowo. Plan i słowa, które właśnie padają, idą do stopki.
            if faza == .mysli || faza == .robi || faza == .odp { spocznij() }
        }
    }
    private var odlozony: Widget?
    // nad: człowiek zajrzał do minutnika albo aplikacji w uchu. To, co było na wierzchu, czeka pod spodem i wraca, gdy tamto się schowa.
    func pokazWidget(_ nowy: Widget, nad: Bool = false) {
        if !nad { podSpodem = nil } else if let w = widget, !(w is ZywyWidget) { podSpodem = w }
        if let a = widget as? MiniAplikacja, a !== nowy {
            a.schowany(self)
            if !zywe.contains(where: { $0 === a }), a.klucz != (nowy as? ZywyWidget)?.klucz { zywe.append(a) } // zasłonięta czeka w uchu notcha
        }
        (nowy as? ZywyWidget)?.odlozony = false
        widget = nowy; widgetOd = 0; widgetNr += 1; stary = false; zasloniety = false
        gra(.swiatlo, 2, 0.2)
    }
    func schowajWidget() {
        widget?.schowany(self); widget = podSpodem; podSpodem = nil; stary = false; zasloniety = false
        if widget != nil { widgetNr += 1; widgetOd = 1 }
    }
    private(set) var podSpodem: Widget?
    // Koniec minutnika przy otwartym przepisie albo grze: tamto zostaje na wierzchu, a Sowa mówi o tym w stopce. Gdy akurat coś robi, zaczeka.
    func powiedzWStopce(_ t: String) { doPowiedzenia = t; dopowiedz() }
    private var doPowiedzenia: String?
    private func dopowiedz() {
        guard let t = doPowiedzenia, faza == nil else { return }
        doPowiedzenia = nil; przyjmij(["t": "odpowiedz", "tekst": t]); zwinO = T + 12
    }
    // Polecenie, które przyszło po widgecie, zaczyna klikać po ekranie: widget nie może go zasłaniać. Otwarta aplikacja wróci, gdy Sowa skończy.
    private func ustapPracy() {
        guard stary, let widget else { return }
        if widget is MiniAplikacja { zasloniety = true; return }
        let nr = podSpodem?.nr ?? widget.nr
        podSpodem = nil; odlozWidget(); wyslij(["t": "schowaj", "co": "widget", "nr": nr])
    }
    // Otwarta aplikacja ma swój czas, choćby po zamknięciu nie miała zostać: „za pół sekundy ruch Sowy” liczy się właśnie wtedy, gdy na nią patrzysz.
    private var zCzasem: [ZywyWidget] {
        guard let z = widget as? ZywyWidget, !zywe.contains(where: { $0 === z }) else { return zywe }
        return zywe + [z]
    }

    // ---------- co teraz widać ----------

    // Widget nie walczy z pracą o miejsce: gdy jest na wierzchu, to, co Sowa słyszy, robi i krótko odpowiada, stoi w stopce pod nim.
    private func obok(_ f: Faza?) -> Bool {
        switch f {
        case nil, .slychac, .mysli, .przerwane, .robi, .plan: return !zasloniety
        case .odp: return !zasloniety && odp.map { !$0.zostaje && $0.wiersze.count <= 2 } == true
        default: return false
        }
    }
    // Pytanie jest najważniejsze. Panel ustawień nie znika sam: na chwilę ustępuje tylko pytaniu, odpowiedzi i temu, co Sowa pokazuje.
    var naWierzchu: Faza? {
        if faza == .pyta { return .pyta }
        if widget != nil, obok(faza) { return .widget }
        if panel, faza != .odp { return nil }
        if let faza { return faza }
        if let p = podglad, p.koniec == nil, !p.oczy.isEmpty, !ustepuje, !skrz { return .podglad }
        return nil
    }
    var stopka: Faza? { naWierzchu == .widget ? faza : nil }
    var tresc: Tresc {
        switch naWierzchu {
        case .slychac, .mysli: return .slowa(mowaNr)
        case .robi, .plan: return .praca(pracaNr)
        case .odp: return .odp(odpNr)
        case .pyta: return zgoda == nil ? .pyta(pytanieNr) : .decyzja(pytanieNr)
        case .przerwane: return .przerwane(odpNr)
        case .widget: return .widget(widgetNr)
        case .podglad: return .podglad
        case nil: return panel ? .panel : skrz && !maCofke ? .skrzydla : .nic
        }
    }
    var trescStopki: Tresc {
        switch stopka {
        case .slychac, .mysli: return .slowa(mowaNr)
        case .robi, .plan: return .praca(pracaNr)
        case .odp: return .odp(odpNr)
        case .przerwane: return .przerwane(odpNr)
        default: return .nic
        }
    }
    var maCofke: Bool { !cofki.isEmpty && naWierzchu != .pyta && naWierzchu != .widget && naWierzchu != .podglad && !(panel && naWierzchu == nil) }
    var zajeta: Bool { naWierzchu != nil || maCofke }
    var panelWidac: Bool { panel && naWierzchu == nil }
    var skrzWidac: Bool { (skrz || panel) && !zajeta }
    var spi: Bool { !mikrofon.wl && !zajeta }
    var pokazUcho: Bool { slucha || !mikrofon.wl || kamera.wl || rozmowa.wl }
    var szerWiersza: F { Self.pracaW }

    private var wierszyPod: F { F(max(0, min(2, wierszeMowy.count) - 1)) * 20 } // o tyle niżej niż przy krótkim zdaniu stoi to, co pod nim
    func wysokosc(_ f: Faza?) -> F {
        let w = wierszyPod
        switch f {
        case .slychac: return maRobione ? yRobione.cel + 24 : 68 + w
        case .mysli: return 112 + w
        case .robi, .plan: return dolRz + 24
        case .odp: return odp?.H ?? 70
        case .pyta: return zgoda == nil ? pytH : 73
        case .przerwane: return 68
        case .widget: return (widget?.H ?? 70) + wysStopki
        case .podglad: return 32 + 5 + (podglad?.wysokosc ?? 92) + 20
        case nil: return 46
        }
    }
    var wysStopki: F { stopka == nil ? 0 : 30 + (stopka == .odp ? F((odp?.wiersze.count ?? 1) - 1) * 21 : 0) }
    // Stopka stoi na dolnej krawędzi i z nią się wysuwa.
    var yStopki: F { dol - 21 }
    var lewy: F { naWierzchu == .widget ? -szerTresci / 2 + 22 : Self.L }

    var pytDymekY: F { 50 + (pyt?.wysokosc ?? 0) + 17 }
    var pytGuzY: F { pytDymekY + (dymek.isEmpty ? 0 : 14 + F(dymek.count) * 20 + 13) + (podpis.isEmpty ? 0 : 20) + 6 }
    var pytH: F { pytGuzY + 36 + 14 }
    var szerTresci: F {
        switch naWierzchu {
        case .odp: return max(Self.pracaW, odp?.W ?? 0)
        case .widget: return max(Self.pracaW, widget?.W ?? 0)
        default: return Self.pracaW
        }
    }

    // ---------- mysz ----------

    var guzTak: CGRect { CGRect(x: 4, y: pytGuzY, width: (Self.R - Self.L - 8) / 2, height: 36) }
    var guzNie: CGRect { CGRect(x: Self.L, y: pytGuzY, width: (Self.R - Self.L - 8) / 2, height: 36) }
    var cofkaY: F { dol - 11 - (cofki.first?.H ?? 38) / 2 } // wiersz z „Cofnij” jedzie na dolnej krawędzi i stoi w tej samej kolumnie co treść nad nim
    var goraCofki: F { cofkaY - max(17, 10 * F(cofki.first?.wiersze.count ?? 1) + 1) }
    var cofkaR: F { max(W.x, Self.pracaW) / 2 - 22 }
    // Przerwać można pracę, schować to, co już jest gotowe.
    var maX: Bool { naWierzchu == .widget || naWierzchu == .mysli || naWierzchu == .robi || naWierzchu == .plan || naWierzchu == .odp }
    var maXS: Bool { stopka == .mysli || stopka == .robi || stopka == .plan }
    var xStopki: CGPoint { CGPoint(x: szerTresci / 2 - 32, y: yStopki) }

    func co(_ x: F, _ yy: F) -> Rzecz? {
        let y = yy - dy
        if zajeta {
            let wx = W.cel / 2
            if maX, hypot(x - (wx - 27), y - uchoY) < 17 { return .x }
            if maleM.cel > 0, hypot(x - (wx - 58), y - uchoY) < 16 { return .mik }
            if naWierzchu == .pyta, zgoda == nil, pytOd > 0.7 { // przycisk, który wyskoczył pod palcem, nie jest zgodą
                if guzTak.insetBy(dx: -2, dy: -2).contains(CGPoint(x: x, y: y)) { return .tak }
                if guzNie.insetBy(dx: -2, dy: -2).contains(CGPoint(x: x, y: y)) { return .nie }
            }
            if naWierzchu == .widget {
                if maXS, hypot(x - xStopki.x, y - xStopki.y) < 15 { return .xs }
                if let i = widget?.trafia(x, y) { return .widget(i) }
            }
            if maCofke, let q = cofki.first, q.etap == .czeka, q.od > 0.4, x > cofkaR - q.w - 3, x < cofkaR + 3, abs(y - cofkaY) < 20 { return .cofnij }
            return nil
        }
        guard skrz || panel else { return nil }
        if y > Self.gy - 4, y < Self.gy + Self.gh + 4 {
            for i in 0..<3 where x > guz[i].x - 3 && x < guz[i].x + 49 { return .guz(i) }
            let l = guz[3].x, p = l + 150
            if x > (panel ? p - 49 : l - 3), x < p + 3 { return .guz(3) }
        }
        if panel {
            for i in suwaki.indices where abs(y - Self.rzad(i)) < 20 && x > Self.tor.minX - 8 && x < Self.tor.maxX + 8 { return .suwak(i) }
            if abs(y - Self.przelY) < 20 { for i in przelaczniki.indices where x > Self.przelX(i) - 4 && x < Self.przelX(i) + Self.przelW(i) + 4 { return .przel(i) } }
            if abs(y - Self.jezykY) < 20, abs(x) < 243 { return .jezyk(min(jezyki.count - 1, Int((x + 243) / Self.jezykW))) }
            for (i, q) in plany.enumerated() where !q.nie && abs(y - q.y.x) < Self.planH / 2 && abs(x) < 248 { return x > 208 ? .planX(i) : .plan(i) }
        } else {
            for i in agenci.indices where !agenci[i].odchodzi && abs(y - agenci[i].wy.x - 8) < 22 && abs(x) < 252 { return x > 206 ? .agentX(i) : .agent(i) }
            for i in zywe.indices where abs(y - zywe[i].wy.x - 8) < 22 && abs(x) < 252 { return x > 206 ? .zywyX(i) : .zywy(i) }
        }
        return nil
    }

    func rusz(_ x: F, _ y: F) {
        mysz = CGPoint(x: x, y: y); jest = true
        if trzymaSuwak >= 0 { ciagnij() }
        if case .widget(let i)? = trzymana { widget?.ciag(i, x, y - dy, self) }
        obudz()
    }

    private func ciagnij() {
        if suwaki[trzymaSuwak].ciagnij(mysz.x, Self.tor) { gra(.stuk, 0, 0); stuknij() }
    }

    // Drugie wciśnięcie albo czytnik w trakcie chwytu: najpierw wraca wartość sprzed niego. Inaczej obniżona, ale nigdy niezatwierdzona ostrożność udawałaby zatwierdzoną.
    func oddajSuwak() {
        guard trzymaSuwak >= 0 else { return }
        let i = trzymaSuwak
        trzymaSuwak = -1; trzymana = nil; wcis = false; suwaki[i].pusc(); suwaki[i].v.cel = przedChwytem
    }

    func wcisnij(zywa: Bool = true) {
        oddajSuwak()
        trzymana = co(mysz.x, mysz.y); wcis = trzymana != nil; nacisnalCzlowiek = zywa
        if case .suwak(let i)? = trzymana { trzymaSuwak = i; przedChwytem = suwaki[i].v.cel; suwaki[i].chwyc(); ciagnij() }
        if case .widget(let i)? = trzymana { widget?.nacisk(i, mysz.x, mysz.y - dy, self) }
        obudz()
    }

    // zywa: kliknął człowiek, a nie program. Zgody na ryzykowną rzecz nie da się wyklikać ani Sowie, ani agentowi.
    func pusc(zywa puscil: Bool = true) {
        let k = trzymana, teraz = co(mysz.x, mysz.y), zywa = puscil && nacisnalCzlowiek
        wcis = false; trzymana = nil; klikaCzlowiek = zywa
        if case .widget(let i)? = k { widget?.pusc(i, self) }
        defer { obudz() }
        if trzymaSuwak >= 0 {
            let i = trzymaSuwak
            trzymaSuwak = -1; suwaki[i].pusc()
            if !zywa, Self.chroni(suwaki[i], suwaki[i].v.cel - przedChwytem) { suwaki[i].v.cel = przedChwytem; return }
            if i == 1 { suwaki[i].zegar = 0 }
            wyslij(["t": "ustaw", "co": suwaki[i].klucz, "v": Double((suwaki[i].v.cel * 1000).rounded() / 1000)])
            return
        }
        guard let k, k == teraz else { return }
        klik(k, zywa: zywa)
    }

    // Program z dostępem do dostępności też umie nacisnąć przycisk. Wyłączyć i zaostrzyć może wszystko, ale słuchać, patrzeć i pytać rzadziej każe Sowie tylko człowiek.
    private func wlacza(_ k: Rzecz) -> Bool {
        switch k {
        case .guz(0): return !mikrofon.wl
        case .guz(1): return !kamera.wl
        case .guz(2): return !rozmowa.wl
        case .mik: return !rozmowa.wl && !mikrofon.wl
        case .przel(let i): return przelaczniki[i].klucz == "widzi" && !przelaczniki[i].wl
        default: return false
        }
    }
    private static func chroni(_ s: Suwak, _ zmiana: F) -> Bool { s.klucz == "pytania" && zmiana < 0 }

    func klik(_ k: Rzecz, zywa: Bool = true) {
        guard zywa || !wlacza(k) else { return }
        klikaCzlowiek = zywa
        switch k {
        case .guz(0): gra(.klik, 0, 0); stuknij(); swiezo = mikrofon.wl; guzik(.mikrofon)
        case .guz(1): gra(.klik, 0, 0); stuknij(); guzik(.kamera)
        case .guz(2): gra(.klik, 0, 0); stuknij(); guzik(.rozmowa)
        case .guz:
            zmien { panel.toggle(); skrz = true }
            gra(panel ? .wyplyw : .zamknij, 0, 0); stuknij(); if !panel { pozaOd = 0 }; wyslij(["t": "panel", "otwarty": panel])
        case .przel(let i):
            przelaczniki[i].na(!przelaczniki[i].wl)
            gra(.klik, 0, 0); stuknij(); wyslij(["t": "ustaw", "co": przelaczniki[i].klucz, "v": przelaczniki[i].wl])
        case .jezyk(let i):
            guard !jezyki[i].wl else { return }
            wybierzJezyk(jezyki[i].klucz)
            gra(.klik, 0, 0); stuknij(); wyslij(["t": "ustaw", "co": "jezyk", "v": jezyki[i].klucz])
        case .planX(let i): plany[i].nie = true; plany[i].a.tempo(Tempo.schodzi); plany[i].a.cel = 0; gra(.klik, 0, 0); wyslij(["t": "plan_usun", "nr": plany[i].nr])
        case .agentX(let i): guard !agenci[i].odchodzi else { return }; wyslij(["t": "agent_stop", "nr": agenci[i].nr]); agenci[i].odchodzi = true; agenci[i].stan = "stop"; laska = 1.4; gra(.klik, 0, 0)
        case .zywyX(let i):
            if !Spr.spokojnie, let z = migawka(.wiersz(zywe[i].wy.x)) { schodzi.append(z) }
            let z = zywe.remove(at: i)
            z.zamknij(self); laska = 1.4; gra(.klik, 0, 0)
            if z is Minutnik { wyslij(["t": "schowaj", "co": "minutnik", "nr": z.nr]) } // mini aplikacja mówi o swoim końcu sama
        case .zywy(let i): zmien { skrz = false; pokazWidget(zywe[i], nad: true) }
        case .agent(let i): wyslij(["t": "agent_pokaz", "nr": agenci[i].nr])
        case .x:
            gra(.zamknij, 0, 0); stuknij(); mrug = 0; luzPo = 0.8
            if naWierzchu == .widget { let nr = widget?.nr ?? 0; zmien { odlozWidget() }; wyslij(["t": "schowaj", "co": "widget", "nr": nr]) }
            else if faza == .odp { schowajOdpowiedz() } else { wyslij(["t": "stop"]) } // resztę pokaże sama Sowa, gdy naprawdę przestanie
        case .xs:
            gra(.zamknij, 0, 0); stuknij()
            if faza == .odp { schowajOdpowiedz() } else { wyslij(["t": "stop"]) }
        case .mik: gra(.klik, 0, 0); stuknij(); guzik(rozmowa.wl ? .rozmowa : .mikrofon)
        case .widget(let i): gra(.klik, 0, 0); widget?.klik(i, self)
        case .tak, .nie:
            guard zgoda == nil, k == .nie || zywa && pytOd > 0.7 else { return }
            rozstrzygnij(k == .tak); stuknij()
            wyslij(["t": "zgoda", "tak": k == .tak])
        case .cofnij:
            guard !cofki.isEmpty, cofki[0].etap == .czeka else { return }
            cofki[0].etap = .cofa; cofki[0].po = 0; cofki[0].u.o = 0.42; cofki[0].u.cel = 0
            gra(.cofnij, 0, 0); stuknij(); mrug = 0
            wyslij(["t": "cofnij", "nr": cofki[0].nr])
        default: break
        }
    }

    private func schowajOdpowiedz() {
        odrzucona = pisana ? odp?.surowy ?? "" : ""
        zmien { spocznij() }; wyslij(["t": "schowaj", "co": "odpowiedz"])
    }

    // „Tak” zamienia się w światło, które leci tam, gdzie zaraz stanie praca. „Nie” zostawia jedno zdanie.
    private func rozstrzygnij(_ tak: Bool) {
        let r = guzTak, k = maPlan ? max(0, krok) : 0
        dymekLeci = tak && !dymek.isEmpty && !Spr.spokojnie
        zmien { zgoda = tak ? 1 : 0; zgodaOd = 0 }
        mrug = 0
        if tak { // światło rodzi się w przycisku i leci na miejsce, w którym zaraz stanie praca
            if !sw.indices.contains(k) { sw = (0...k).map { Swietlik(Self.L + 5, 49, F($0) * 1.7) } }
            sw[k].lata = false; sw[k].start = true; sw[k].osiadl = false; sw[k].b = 0
            if dymek.isEmpty { sw[k].x.skok(r.midX); sw[k].y.skok(r.midY); sw[k].j.skok(1.15); sw[k].y.v = -90 } else { sw[k].j.skok(0) } // dymek odlatuje w prawo: światło nie leci mu naprzeciw, tylko zapala się na miejscu
        }
        gra(tak ? .leci : .zamknij, 0, 0)
        zwinO = T + (tak ? 2.6 : 2.0)
    }
    // Iks na widgecie: to, co żyje, wraca do ucha notcha, reszta znika.
    private func odlozWidget() {
        let z = widget as? ZywyWidget
        schowajWidget()
        guard let z else { return }
        if !z.zyje { zywe.removeAll { $0 === z }; z.zamknij(self); return }
        z.odlozony = true
        if !zywe.contains(where: { $0 === z }) { zywe.append(z) }
    }

    func przewijaj(_ o: F) {
        guard naWierzchu == .odp, let u = odp, u.nadmiar > 0 else { return }
        przewin.skok(ogr(przewin.x - o, 0, u.nadmiar)); obudz()
    }

    // ---- plik upuszczony na Sowę ----
    var blisko: F { // jak blisko dzioba: od 0 do 1, a -1, gdy nikt nic nie niesie
        if plik != nil { return 1 } // także po połknięciu: karta pliku wyrasta z tego, co już widać
        guard wlecze, jest, !zajeta, !panel else { return -1 }
        // Liczy się odległość od samego notcha: karty przeglądarki tuż pod nim mają zostać dostępne, póki plik jest nad nimi, a nie przy Sowie.
        return gladko((130 - hypot(max(0, abs(mysz.x) - notch.width / 2), max(0, mysz.y - notch.height))) / 100)
    }
    private var trawi: Bool { plik?.polkniety == true }
    func upusc(_ ikona: CGImage?) {
        wlecze = false; skrz = false
        plik = Polykany(ikona: ikona, x: Spr(mysz.x, 0.20, 1), y: Spr(mysz.y - dy, 0.20, 1))
        plik?.x.cel = 0; plik?.y.cel = 86; plik?.s.cel = 0.06
        obudz()
    }

    // ---------- czas ----------

    func krok(do teraz: Double) {
        let nowe = F(teraz), minelo = max(0, nowe - T), dt = min(minelo, 0.05)
        if T == 0 { T = nowe; krok(do: teraz); return }
        let n = max(1, Int((dt * 240).rounded()))
        for q in zCzasem { q.uplynelo(minelo, self) } // czas idzie też wtedy, gdy obraz stoi
        zywe.removeAll { q in q.odlozony && !q.zyje && widget !== q && { q.zamknij(self); return true }() } // nie ma już na co czekać
        nast -= minelo - dt
        T = nowe - dt
        // Przed krokami, nie po nich: inaczej nowa treść stałaby przez jedną klatkę w wyspie o starym rozmiarze.
        if !potem.isEmpty, !dopowiada { nadrob() } else if faza == .pyta, zgoda == 1, !dopowiada, trwaPraca { zmien { wejdz(maPlan ? .plan : .robi) } }
        if naWierzchu == .widget { widget?.przedRuchem(self) }
        for _ in 0..<n { T += dt / F(n); tik(dt / F(n)) }
        T = nowe
        if naWierzchu == .widget { widget?.klatka(self) }
        policzPobudke()
    }

    // Bieżący krok jedzie na górę, gdy plan się zwija; pozostałe gasną tam, gdzie stały, więc nic przez nic nie przejeżdża.
    var gora: F { maPlan || cytat.isEmpty ? 49 : 73 }
    func yRzedu(_ i: Int) -> F { maPlan && i == krok ? miedzy(gora, rz[i].y.x, 1 - ogr(zwiniety.x)) : rz[i].y.x }

    func ulozRzedy(skok: Bool) {
        // Rozwinięty plan stoi cały, zwinięty zostawia tylko to, co teraz: resztę widać jako światła w uchu notcha.
        let y0 = gora
        var y = y0
        for i in rz.indices {
            rz[i].y.cel = maPlan ? y : krokCzeka ? rz[i].y.x : y0
            if skok { rz[i].y.skok(rz[i].y.cel) }
            y += 27 + (i == krok && rz[i].pa.cel > 0 ? 17 : 0)
        }
        let podKrokiem: F = rz.indices.contains(krok) && rz[krok].pa.cel > 0 ? 17 : 0
        dolRz = !maPlan ? max(y0, krokCzeka ? rz[0].y.x : 0) : zwiniety.cel > 0.5 ? y0 + podKrokiem : y - 27
    }

    private func tik(_ d: F) {
        od += d; odStopki += d; pytOd += d; akcjaOd += d; planOd += d; mysliOd += d; laska = max(0, laska - d); luzPo = max(0, luzPo - d)
        // Wiersz z „Cofnij” stoi na dolnej krawędzi: nowa treść wchodzi nad niego dopiero, gdy krawędź zjedzie z nim niżej.
        if maCofke, naWierzchu != nil, cofki[0].a.x > 0.05, od > zwloka, od - d <= zwloka + 0.0001, dol < wysokosc(naWierzchu) + cofki[0].H - 14, !Spr.spokojnie { od = zwloka }
        // Oczy agentów wracają z podglądu do ucha przez miejsce, w którym staną słowa: te czekają kilka klatek, aż oczy je miną.
        if naWierzchu != nil, od > zwloka, od - d <= zwloka + 0.0001, !Spr.spokojnie, let r = podglad?.wDrodze(Double(T), ucho: uchoAgenta), r.maxY > 42 { od = zwloka }
        // Stopka stoi na krawędzi, więc pokazuje się dopiero, gdy ta dojeżdża: wcześniej słowa leciałyby razem z nią przez pół wyspy.
        if stopka != nil, odStopki > zwlokaStopki, odStopki - d <= zwlokaStopki + 0.0001, !Spr.spokojnie, abs(plyn.h.x - plyn.cel) > 22 || podglad?.wDrodze(Double(T), ucho: uchoAgenta) != nil { odStopki = zwlokaStopki }
        // Słowa kroku wchodzą za światłem, nie pod nim: dopóki świetlik nie minie ich początku, czekają te dwie, trzy klatki.
        if naWierzchu == .robi, planOd < 0.35, od > zwloka, od - d <= zwloka + 0.0001, !Spr.spokojnie, let s = sw.first, s.j.x > 0.15, s.x.x > Self.L + 14 { od = zwloka }
        if tresc == .odp(odpNr) ? od > zwloka : trescStopki == .odp(odpNr) && odStopki > zwlokaStopki { swieciOd += d }
        if let z = zwinO, T >= z, !(jest && nadWyspa && faza == .odp) { zmien { spocznij() } } // kursor na odpowiedzi trzyma ją otwartą
        for i in zegary.indices where zegary[i] > 0 || maMiejsce(i) { zegary[i] += d }

        // Najazd: kursor w przelocie niczego nie otwiera. Skrzydła składają się, gdy odjedzie, a panel zamyka tylko iks.
        let naNotchu = jest && (maNotch || widac.cel > 0) && abs(mysz.x) < notch.width / 2 + 3 && mysz.y < notch.height + 2
        if !skrz, !zajeta {
            czeka = naNotchu && !wlecze && luzPo == 0 ? czeka + d : 0
            if czeka > 0.11 { skrz = true; czeka = 0; pozaOd = 0; mrug = 0; gra(.otworz, 0, 0); stuknij(); wyslij(["t": "skrzydla"]) }
        }
        if skrz, !panel {
            pozaOd = nadWyspa ? 0 : pozaOd + d
            if pozaOd > 0.34, laska == 0 || zajeta { zmien { skrz = false }; swiezo = false; if zajeta { luzPo = 0.2 } }
        }
        if zajeta, !panel, skrz { zmien { skrz = false } }
        // Co zmieniło się samo (podgląd ustąpił kursorowi, skończyło się pytanie nad panelem), też wchodzi od początku.
        if doPowiedzenia != nil { dopowiedz() }
        if tresc != bylo { zeszlo(nil) } else if trescStopki != byloWStopce { zeszlaStopka(nil) }
        for i in schodzi.indices { schodzi[i].od += d }
        if !schodzi.isEmpty { schodzi.removeAll { $0.koniec } }

        let k: Rzecz? = jest ? (wcis ? trzymana : co(mysz.x, mysz.y)) : nil
        let f = naWierzchu, bl = blisko

        // ---- rozmiar: szerokość, wysokość i rogi zawsze w jednym tempie ----
        var cw = notch.width, ch: F = 32
        if bl >= 0, !zajeta { cw = miedzy(250, 300, bl); ch = miedzy(62, 118, bl) }
        else if zajeta { cw = szerTresci; ch = wysokosc(f) + (maCofke ? cofki[0].H : 0) }
        else if panel { let ile = plany.filter { !$0.nie }.count; cw = skrzW; ch = 411 + (ile > 0 ? F(ile) * Self.planH + 8 : 0) }
        else if skrz { let ile = agenci.filter { !$0.odchodzi }.count + zywe.count; cw = skrzW; ch = ile > 0 ? Self.wierszX(ile - 1) + 40 : 78 }
        else if !agenci.isEmpty || !zywe.isEmpty { cw = notch.width + max(124, 2 * (30 + 15 * F(agenci.count) + zywe.reduce(0) { $0 + $1.szerUcha + 6 })) }
        else if pokazUcho { cw = notch.width + 96 }
        // A gdy wyspa maleje, czeka, aż to, co stało nad „Cofnij”, zgaśnie: inaczej ten wiersz wjechałby na gasnące słowa.
        if maCofke, !schodzi.isEmpty, ch + dy < plyn.cel { cw = W.cel; ch = plyn.cel - dy }
        // Przyciski skrzydeł najpierw gasną, a dopiero potem brzeg rusza na ich miejsce. Za oczami agentów, które wracają do ucha, zamyka się krok w krok.
        if cw <= W.cel, ch + dy <= plyn.cel, !zajeta, !skrzWidac, bl < 0, aGuz.contains(where: { $0.x > 0.35 }) { cw = W.cel; ch = plyn.cel - dy }
        if let r = podglad?.wDrodze(Double(T), ucho: uchoAgenta) { cw = max(cw, min(W.x, 2 * (r.maxX + 16))); ch = max(ch, min(plyn.h.x - dy, r.maxY + 12)) }
        if cw != W.cel || ch + dy != plyn.cel { tempoWyspy = cw * (ch + dy) > W.x * plyn.h.x ? Tempo.rosnie : Tempo.maleje }
        W.tempo(tempoWyspy); W.cel = cw; W.krok(d); plyn.krok(d, ch + dy, tempoWyspy)
        wierszyStopki.tempo(tempoWyspy); wierszyStopki.krok(d) // krok w krok z krawędzią, więc pierwszy wiersz stoi, gdy pod nim robi się miejsce na drugi
        // Na ekranie bez notcha schowana wyspa nie zostawia po sobie nic.
        widac.cel = ch > 32 || cw > notch.width || !W.stoi || !plyn.stoi ? 1 : 0; widac.o = widac.cel > 0 ? 0.05 : 0.12; widac.krok(d)

        // ---- skrzydła rosną razem z wyspą ----
        roz.tempo(skrzWidac ? Tempo.wchodzi : zajeta ? Tempo.schodzi : Tempo.maleje); roz.cel = skrzWidac && maleX.x < 0.1 && maleM.x < 0.1 ? 1 : 0; roz.krok(d) // małe przyciski stoją w tych samych rogach co duże, więc jedne czekają na drugie
        for (i, g) in guz.enumerated() { // przycisk wychodzi, gdy brzeg go mija i nikt już na jego miejscu nie stoi: ani oczy, ani światło z ucha
            let skraj = i == 3 ? g.x + g.w : -g.x, dokad = wUchu.cel > 0 ? ox.x : 0, oczyTedy = max(ox.x, dokad) + 15 > g.x && min(ox.x, dokad) - 15 < g.x + g.w
            let poKolei = i == 3 || i == 2 || aGuz[i + 1].x > 0.15 // od notcha na zewnątrz, tak jak jedzie brzeg
            let chce = roz.cel > 0 && (aGuz[i].x > 0.1 || poKolei && W.x / 2 > skraj - 20 && !oczyTedy && !gasnaSlowa && !zajete(g.x, g.x + g.w, .glos, .plan, .agenci, .znaki, .przyciski))
            aGuz[i].tempo(chce ? (0.20, 1) : Tempo.schodzi); aGuz[i].cel = chce ? 1 : 0; aGuz[i].krok(d)
        }
        for i in 0..<4 { naj[i].cel = k == .guz(i) ? 1 : 0; naj[i].krok(d); wc[i].cel = wcis && trzymana == .guz(i) ? 1 : 0; wc[i].krok(d) }
        iks.cel = panel ? 1 : 0; iks.krok(d); okoK.cel = kamera.wl ? 0 : 1; okoK.krok(d)
        let nowyPod = !skrzWidac || !schodzi.isEmpty ? "" : k == .guz(0) ? (mikrofon.wl ? tr("Wycisz mikrofon") : tr("Włącz mikrofon")) : k == .guz(1) ? (kamera.wl ? tr("Wyłącz kamerę") : tr("Włącz kamerę")) : k == .guz(2) ? (rozmowa.wl ? tr("Skończ rozmowę") : tr("Zacznij rozmowę")) : ""
        if !nowyPod.isEmpty, nowyPod != podT { if pod.x < 0.05 { podT = nowyPod } else { pod.cel = 0 } }
        if nowyPod == podT, !nowyPod.isEmpty { pod.cel = 1 }
        if nowyPod.isEmpty { pod.cel = 0 }
        pod.o = pod.cel > 0 ? 0.24 : 0.13; pod.krok(d)

        // ---- suwaki ----
        var pokaz = -1
        for i in suwaki.indices {
            suwaki[i].krok(d, trzymany: trzymaSuwak == i, naj: k == .suwak(i))
            if panelWidac, trzymaSuwak == i || suwaki[i].od < 1.25 { pokaz = i }
            if suwaki[i].zegar >= 0 { // cierpliwość widać od razu: tyle Sowa czeka na ciąg dalszy
                suwaki[i].zegar += d
                if suwaki[i].zegar >= 0.5 + 2.5 * suwaki[i].v.cel { suwaki[i].zegar = -1; mrug = 0 } else { suwaki[i].od = 0 }
            }
        }
        for i in przelaczniki.indices { przelaczniki[i].krok(d, naj: k == .przel(i), wcis: wcis && trzymana == .przel(i)) }
        for i in jezyki.indices { jezyki[i].krok(d, naj: k == .jezyk(i), wcis: wcis && trzymana == .jezyk(i)) }
        var y = Self.planY
        for i in plany.indices {
            if !plany[i].nie { plany[i].y.cel = y; y += Self.planH }
            plany[i].n.cel = k == .plan(i) || k == .planX(i) ? 1 : 0
            plany[i].y.krok(d); plany[i].a.krok(d); plany[i].j.krok(d); plany[i].n.krok(d)
        }
        if plany.contains(where: { $0.nie }) { plany.removeAll { $0.nie && $0.a.x < 0.01 } }
        func V(_ i: Int) -> F? { pokaz == i ? suwaki[i].v.x : nil }

        // ---- treść ----
        tikTresci(d, f, k)
        tikAgentow(d, k)

        // ---- głowa Sowy ----
        // Między uchem a miejscem pod notchem oczy przechodzą za nim, a nie po wyspie: najpierw się chowają, potem wychodzą z drugiej strony.
        var gy: F = 15, s: F = 1, ucho: F = 0 // ucho: ile od lewego brzegu; 0 to miejsce za notchem albo pod nim
        if bl >= 0, !zajeta { gy = miedzy(47, 66, bl); s = miedzy(1.3, 2.0, bl) }
        else if zajeta { ucho = 34 }
        else if skrz || panel { gy = pod.cel > 0 ? 46.5 : 50; s = 1.32 }
        else if !agenci.isEmpty || !zywe.isEmpty { ucho = 32 }
        else if pokazUcho { ucho = 24 }
        if ucho > 0 {
            if wUchu.x < 0.03 { odBrzegu.skok(ucho) } else { odBrzegu.cel = ucho }
            let przycisk = ox.x > 18 - notch.width / 2 && aGuz[..<3].contains { $0.x > 0.2 } // są jeszcze za notchem, a na ich drodze gaśnie przycisk
            oy.cel = uchoY; wUchu.cel = oy.x < uchoY + 9 && !przycisk ? 1 : 0
        } else { wUchu.cel = 0; oy.cel = wUchu.x < 0.35 ? gy : uchoY }
        odBrzegu.krok(d); wUchu.krok(d); oy.krok(d); os.cel = s; os.krok(d)
        ox.skok(min(0, -W.x / 2 + odBrzegu.x) * wUchu.x)

        var px: F = 0, py: F = 0, obrot: F = V(2).map { -0.36 * $0 } ?? 0
        if !zajeta, !skrz, !agenci.isEmpty { px = 0.95; py = 0.15 }
        if bl >= 0, !zajeta { px = ogr(mysz.x / 90, -1, 1); py = ogr((mysz.y - dy - oy.x) / 60, -1, 1) }
        if skrzWidac, jest { px = ogr((mysz.x - ox.x) / 105, -1, 1); py = ogr((mysz.y - dy - oy.x) / 55, -1, 1) }
        if zajeta { (px, py, obrot) = spojrzenie(f) }
        if let dlon { px = dlon.x; py = dlon.y } // ręka przed kamerą jest ważniejsza od wszystkiego: widać, że Sowa ją złapała
        wx.cel = px; wy.cel = py; wx.krok(d); wy.krok(d); obr.cel = obrot; obr.krok(d); zr.cel = 1; zr.krok(d)

        let zerka = skrz && !swiezo
        let cel: (F, F) = spi ? (1, kamera.wl ? 0.45 : zerka ? 0.62 : 1) : polyka > 0 ? (1, 1) : wcis && trzymana == .guz(0) && mikrofon.wl ? (0.66, 0.66) : (0, 0)
        pow[0].o = cel.0 > 0 ? 0.40 : 0.22; pow[1].o = cel.1 > 0 ? 0.34 : 0.42 // zasypia ciężko, a budzi się po jednym oku
        if polyka > 0 { polyka -= d; pow[0].o = 0.20; pow[1].o = 0.20 }
        pow[0].cel = cel.0; pow[1].cel = cel.1; pow[0].krok(d); pow[1].krok(d)

        paszcza.cel = bl >= 0 && !zajeta && !trawi ? miedzy(1, 2.1, bl) : 1; paszcza.krok(d)
        let proba = V(4).map { $0 * max(0, sin(T * 15) * 0.7 + 0.35 * sin(T * 23)) } ?? 0
        dz.cel = trawi ? 0 : bl >= 0 && !zajeta ? 1.25 * bl : max(proba, rozmowa.wl ? glosSowy : 0, widget?.dziob ?? 0); dz.krok(d)
        pyta.cel = V(3).map { 0.25 + 0.75 * $0 } ?? (f == .pyta && zgoda == nil ? 1 : 0); pyta.krok(d)
        ot.cel = faza == .przerwane && zajeta ? 0.30 : V(0).map { miedzy(0.62, 1.2, $0) } ?? (faza == .odp && zajeta && czytanie != nil ? F(czytanie!.chwila(Double(T)).powieka) : 1); ot.krok(d)
        let szum = 0.55 + 0.45 * abs(sin(T * 9.5)) * (0.6 + 0.4 * sin(T * 4.1))
        let czekaNaGlos = 0.30 + 0.32 * abs(sin(T * 5.3) * sin(T * 2.1)) // teraz można mówić
        glos.cel = !mikrofon.wl ? 0 : V(0).map { $0 * szum } ?? (f == .slychac ? max(0.12, poziom) : f == .pyta || f == .widget && widget?.slucha == true ? max(poziom, czekaNaGlos) : skrz || panel ? max(0.62, poziom) : max(0.16, poziom)); glos.krok(d)
        mrug += d; nast -= d
        if nast < 0 { if !spi { mrug = 0 }; nast = 2.6 + 1.9 * abs(sin(T * 3.7)) }
        blask = max(0, blask - d * 1.1)

        if plik != nil {
            plik!.od += d; plik!.x.krok(d); plik!.y.krok(d); plik!.s.krok(d)
            if !plik!.polkniety, plik!.od > 0.24 { plik!.polkniety = true; gra(.gul, 0, 0); zr.v = 8; mrug = 0; plyn.plusk(230) }
            if plik!.od > 0.56, odlozony != nil || plik!.od > 1.6 { plik = nil; if let o = odlozony { odlozony = nil; zmien { pokazWidget(o); if faza == .mysli || faza == .robi { spocznij() } } } }
        }
    }
    var polyka: F = 0 // zamyka oczy na chwilę, gdy wspomnienie wpada jej do głowy

    var nadWyspa: Bool { jest && abs(mysz.x) < W.cel / 2 + 16 && mysz.y < plyn.cel + 16 }

    private func tikTresci(_ d: F, _ f: Faza?, _ k: Rzecz?) {
        pierwszy.krok(d); przewin.krok(d)
        for i in slowa.indices { slowa[i].krok(d, T) }
        for i in ginace.indices { ginace[i].krok(d, T) }
        wpuscSlowa(d)
        if !ginace.isEmpty { ginace.removeAll { T - $0.od > Slowo.gasnie } }
        if case .praca = tresc { cyt.cel = 1 } else if case .slowa = tresc { cyt.skok(0) }
        cyt.krok(d)
        // Słupki głosu mają jedno miejsce w uchu, a pod widgetem jedno w stopce.
        let cicho = !zajeta && !skrz && !panel && agenci.isEmpty && zywe.isEmpty && pokazUcho && blisko < 0
        let chceGlos = (cicho || f == .slychac || f == .pyta && zgoda == nil && mikrofon.wl || f == .widget && widget?.slucha == true && mikrofon.wl && stopka == nil) && !chceMikrofon(f)
        let odchodza = maleX.cel == 0 && maleX.x > 0.15 || maleM.cel == 0 && maleM.x > 0.15 // iks, który zostaje, dzieli ucho ze słupkami, a ten, który gaśnie, najpierw ma zgasnąć
        if chceGlos || aPaski.x < 0.02 { odsun.cel = chceIks(f) || maleX.x > 0.15 ? 1 : 0 } else { odsun.skok(odsun.x) } // najpierw słupki robią miejsce, potem zapala się iks; te, które gasną, już się nie ruszają
        if aPaski.x < 0.02 { odsun.skok(odsun.cel) } else { odsun.krok(d) }
        aPaski.cel = chceGlos && (aPaski.x > 0.5 || W.x / 2 - notch.width / 2 > 42 && abs(W.x - W.cel) < 44 && !odchodza && !zajete(paskiX, paskiX + 22, .plan, .agenci, .znaki, .skrzydla)) ? 1 : 0; aPaski.krok(d)
        jasnoSlow.cel = naZywo || faza == .slychac ? 1 : 0; jasnoSlow.krok(d)
        let wSlowach = f == .slychac && maRobione
        if wSlowach, 73 + wierszyPod > yRobione.cel || ginace.isEmpty { yRobione.cel = 73 + wierszyPod } // słowa, których już nie ma, najpierw gasną
        aRobione.tempo(wSlowach || krokStoi ? Tempo.wchodzi : Tempo.schodzi)
        let podKrokiem = (maCofke ? goraCofki : dol) - (krokStoi ? rz.first?.y.x ?? 0 : yRobione.x)
        aRobione.cel = (krokStoi || wSlowach) && (aRobione.x > 0.1 || (krokStoi || od > zwloka) && podKrokiem > 11) ? 1 : 0 // wchodzi, gdy zejdzie to, co było przedtem, a krawędź albo „Cofnij” zrobią mu miejsce
        yRobione.krok(d); aRobione.krok(d); robione.krok(d)
        if stopka == .slychac || stopka == .mysli { tasma.cel = max(0, tasmy - (szerTresci - 94)); if slowa.count < 3 || odStopki <= zwlokaStopki + 0.03 { tasma.skok(tasma.cel) } }
        tasma.wCzasie(0.26, droga: 150); tasma.krok(d) // kilka porcji zdania potrafi przyjść naraz
        mglaTasmy.cel = tasma.cel - tasma.x > 4 ? 26 : 0; mglaTasmy.krok(d)
        if rz.indices.contains(max(0, krok)) {
            let r = rz[max(0, krok)], t = r.pa.cel > 0 ? r.pod.t : r.t.t
            if stopka == .robi || stopka == .plan { robiTeraz.na(t) } else if robiTeraz.t != t { robiTeraz = Podmiana(t) }
        }
        robiTeraz.krok(d)
        aPod.tempo(f == .podglad ? Tempo.wchodzi : Tempo.schodzi); aPod.cel = f == .podglad && od > zwloka ? 1 : 0; aPod.krok(d)
        if let p = podglad { // zasłania to, co pod notchem: gdy sięgasz tam kursorem, oko chowa się do ucha i wraca, gdy odejdziesz
            let nad = jest && abs(mysz.x) < Self.pracaW / 2 + 12 && mysz.y < notch.height + p.wysokosc + 40
            obokOd = nad ? 0 : obokOd + d
            ustepuje = nad || ustepuje && obokOd < 0.6
        } else { ustepuje = false }
        let oczyWyszly = f == .podglad && (podglad?.widac == true || !gasnaSlowa) // oko nie wylatuje na słowa, które jeszcze gasną
        podglad?.pokaz(oczyWyszly, Double(T)); podglad?.odbierz(Double(T)); podglad?.krok(d, widac: aPod.x > 0.01)
        if let p = podglad, p.koniec != nil, aPod.x == 0, p.wyszlo(0, Double(T), spokojnie: Spr.spokojnie) < 0.01 { podglad = nil }

        // ---- zgoda ----
        nTak.cel = k == .tak ? 1 : 0; nNie.cel = k == .nie ? 1 : 0; wcTak.cel = wcis && trzymana == .tak ? 1 : 0; wcNie.cel = wcis && trzymana == .nie ? 1 : 0
        nTak.krok(d); nNie.krok(d); wcTak.krok(d); wcNie.krok(d); zgodaOd += d

        // ---- małe przyciski w uchu ----
        let sieganie = jest && nadWyspa, wolno = roz.x < 0.1, bok = W.x / 2
        maleX.tempo(maleX.cel > 0 ? (0.28, 0.86) : Tempo.schodzi); maleM.tempo(maleM.cel > 0 ? (0.28, 0.86) : Tempo.schodzi)
        maleX.cel = wolno && chceIks(f) && (maleX.x > 0.1 || bok - 41 > notch.width / 2 && !zajete(bok - 39, bok - 15, .plan, .agenci, .znaki, .glos)) ? 1 : 0; maleX.krok(d)
        maleM.cel = wolno && chceMikrofon(f) && (maleM.x > 0.1 || bok - 72 > notch.width / 2 && !zajete(bok - 70, bok - 46, .plan, .agenci, .znaki, .glos)) ? 1 : 0; maleM.krok(d)
        // Iks w stopce stoi na krawędzi. Gdy krawędź ma pojechać dalej, gaśnie tam, gdzie stał, i zapala się na nowym miejscu, zamiast sunąć po wierszach.
        let stanie = CGPoint(x: szerTresci / 2 - 32, y: plyn.cel - dy - 21)
        if maleXS.x < 0.05 { gdzieXS = stanie }
        maleXS.cel = maXS && sieganie && hypot(stanie.x - gdzieXS.x, stanie.y - gdzieXS.y) < 3 && abs(yStopki - gdzieXS.y) < 6 ? 1 : 0
        maleXS.tempo(maleXS.cel > 0 ? (0.28, 0.86) : Tempo.schodzi); maleXS.krok(d); najXS.cel = k == .xs ? 1 : 0; najXS.krok(d)
        najX.cel = k == .x ? 1 : 0; najM.cel = k == .mik ? 1 : 0; najX.krok(d); najM.krok(d)

        // ---- widget ----
        if let widget, f == .widget {
            widgetOd += d; widget.tik(d, widgetOd, self)
            if widget.samSieChowa, widgetOd > 5, !sieganie, faza == nil { zmien { schowajWidget() } } // reszta czasu mija w uchu notcha, jako mały księżyc
        }

        tikCofek(d, k)
        tikRzedow(d, f)
        tikZnakow(d, f)
        tikSwiatel(d, f)
    }

    // ---------- prawe ucho ----------

    // Głos, znaczki planu, agenci, minutniki i małe przyciski mieszkają w jednym rogu. Kto wchodzi, czeka, aż poprzedni zgaśnie albo się
    // odsunie, więc dwa znaki nigdy nie świecą jeden na drugim. Kto już stoi, tego nikt nie wygania.
    enum Lokator { case glos, plan, agenci, znaki, przyciski, skrzydla } // znaki: minutniki i mini aplikacje
    private func zajete(_ a: F, _ b: F, _ kto: Lokator...) -> Bool {
        func tu(_ x0: F, _ x1: F) -> Bool { x0 < b + 2 && x1 > a - 2 }
        func jest(_ s: Spr) -> Bool { s.cel > 0 || s.x > 0.1 } // także ten, kto właśnie ruszył: dwa znaki nie zaczynają wchodzić w tej samej chwili
        func znak(_ q: ZywyWidget) -> Bool { !q.naLiscie && jest(q.uj) && tu(q.ux.x - q.szerUcha / 2, q.ux.x + q.szerUcha / 2) }
        return kto.contains { q in
            switch q {
            case .glos: return jest(aPaski) && tu(paskiX, paskiX + 22)
            case .plan: return jest(aZnaki) && tu(znakX(0) - 3, znakX(znaki.count - 1) + 3) || sw.contains { $0.j.x > 0.06 && wUchu($0) && tu($0.x.x - 3, $0.x.x + 3) }
            case .agenci: return agenci.contains { !$0.wRzedzie && jest($0.j) && tu($0.x.x - 4, $0.x.x + 4) }
            case .znaki: return zywe.contains(where: znak) || gasnace.contains(where: znak)
            case .skrzydla: return jest(aGuz[3]) && tu(guz[3].x, guz[3].x + guz[3].w)
            case .przyciski: return jest(maleX) && tu(W.x / 2 - 39, W.x / 2 - 15) || jest(maleM) && tu(W.x / 2 - 70, W.x / 2 - 46)
            }
        }
    }
    private func chceIks(_ f: Faza?) -> Bool { maX && (jest && nadWyspa || f == .widget && widgetOd > 0.4 || odp?.zostaje == true && f == .odp) }
    private func chceMikrofon(_ f: Faza?) -> Bool {
        zajeta && (f == .pyta && zgoda == nil && !mikrofon.wl || rozmowa.wl || jest && nadWyspa && f != .slychac && f != .widget && f != .podglad && f != .przerwane)
    }
    // Obrazek tego, co schodzi, jeszcze widać. Światła i przyciski, które mają stanąć w tym samym miejscu, czekają te parę klatek.
    private var gasnaSlowa: Bool { schodzi.contains { $0.a > 0.25 } }
    var paskiX: F { W.x / 2 - miedzy(35, 46, otwarcie) - 31 * ogr(odsun.x) }
    func znakX(_ i: Int) -> F { W.x / 2 - 24 - 13 * F(znaki.count - 1 - i) }
    private func wUchu(_ s: Swietlik) -> Bool { s.y.x < uchoY + 5 && s.x.x > notch.width / 2 }

    // Znaczki planu zapalają się raz i zostają: przy następnym kroku kółko przechodzi dalej, a reszta ani drgnie.
    private func tikZnakow(_ d: F, _ f: Faza?) {
        let chce = maPlan && f == .plan && zwiniety.cel > 0
        if chce { znaki = rz.enumerated().map { i, q in let g = ogr(q.pt.x), t = ogr(2 * q.j.x - 1); return ZnakPlanu(zrobiony: g, teraz: t * (1 - g), swieci: i == krok ? 1 - t : 0) } } // gasną takie, jakie były
        aZnaki.tempo(chce ? Tempo.wchodzi : Tempo.schodzi)
        aZnaki.cel = chce && (aZnaki.x > 0.1 || !zajete(znakX(0) - 3, znakX(znaki.count - 1) + 3, .glos, .agenci, .znaki, .przyciski, .skrzydla)) ? 1 : 0; aZnaki.krok(d)
        if !chce, aZnaki.x == 0 { znaki = [] }
    }

    private func odslonCofke() { // zasłonięta na chwilę wejdzie jak nowa
        cofkaOd = 0
        if !cofki.isEmpty, cofki[0].etap == .czeka { cofki[0].a.skok(0); cofki[0].gz.skok(0); cofki[0].lj.skok(0) }
    }
    private func tikCofek(_ d: F, _ k: Rzecz?) {
        guard var q = cofki.first, maCofke else {
            odslonCofke(); return
        }
        cofkaOd += d; q.od += d; q.po += d
        q.n.cel = k == .cofnij ? 1 : 0; q.wc.cel = wcis && trzymana == .cofnij ? 1 : 0
        switch q.etap {
        case .czeka:
            // Wchodzi dopiero, gdy krawędź zjedzie i zrobi jej miejsce pod tym, co już stoi.
            // Krok i słowa, które dopiero gasną, też jeszcze zajmują miejsce.
            let wolne = (aRobione.x < 0.1 || goraCofki > yRobione.x + 10) && !ginace.contains { 47 + 20 * (F($0.rzad) - pierwszy.x) + 10 > goraCofki }
            if q.a.cel == 0 { q.a.cel = cofkaOd > 0.10 && abs(plyn.h.x - plyn.cel) < 12 && wolne ? 1 : 0; q.stoi = cofkaOd }
            q.gz.cel = q.a.cel > 0 && cofkaOd > q.stoi + 0.08 ? 1 : 0; q.lj.cel = q.gz.cel
            if q.od > 0.8, k != .cofnij { q.minelo += d } // kursor na przycisku zatrzymuje czas
            q.u.cel = ogr(q.minelo / q.ile)
            if q.minelo > q.ile + 0.12 { q.etap = .mija; q.po = 0; q.gz.cel = 0; if !q.pamiec { q.lj.cel = 0; q.a.cel = 0 } }
        case .cofa:
            if q.po > 0.46 { q.gz.cel = 0; q.lj.cel = 0 }
            q.a.cel = q.po < 0.40 || q.po > 2.2 ? 0 : 1
            if q.po > 2.5 { cofki.removeFirst(); cofkaOd = 0; return }
        case .mija:
            if q.pamiec {
                if q.po > 1.86, !q.polknela { q.polknela = true; zr.v = 9; blask = 1; polyka = 0.5; gra(.pamiec, 0, 0); wyslij(["t": "zapamietane", "nr": q.nr]) }
                if q.po > 2.7 { cofki.removeFirst(); cofkaOd = 0; return }
            } else if q.po > 0.3 { wyslij(["t": "przepadlo", "nr": q.nr]); cofki.removeFirst(); cofkaOd = 0; return }
        }
        q.u.krok(d); q.a.krok(d); q.gz.krok(d); q.lj.krok(d); q.n.krok(d); q.wc.krok(d)
        cofki[0] = q
    }

    private func tikRzedow(_ d: F, _ f: Faza?) {
        guard !rz.isEmpty else { return }
        let praca = faza == .plan || faza == .robi
        if maPlan, praca {
            if let k = krokOdPlanu, planOd > 0.62 { krokOdPlanu = nil; if krok < 0 { idzDo(k) } }
            // Lista zostaje tyle, ile trwa jej przeczytanie, a potem oddaje miejsce ekranowi. Kursor rozwija ją z powrotem.
            let czytanie = 1.6 + 0.42 * F(rz.count), zwin = rz.count > 2 && planOd > czytanie && !(jest && nadWyspa)
            zwiniety.cel = zwin ? 1 : 0; zwiniety.krok(d)
        }
        if praca, akcjaOd > 1.1, krok >= 0, sw.indices.contains(krok), rz.indices.contains(krok), !sw[krok].lata, rz[krok].pt.cel == 0 { sw[krok].lata = true; sw[krok].b = 0 } // cisza po akcji: znowu myśli
        ulozRzedy(skok: false)
        for i in rz.indices {
            rz[i].a.skok(maPlan && i != krok ? 1 - gladko(ogr(zwiniety.x) * 3) : 1)
            rz[i].t.krok(d); rz[i].pod.krok(d); rz[i].y.krok(d); rz[i].a.krok(d); rz[i].j.krok(d); rz[i].pa.krok(d)
            // Ptaszka rysuje światło, więc zaczyna go dopiero, gdy doleci do swojego kroku.
            if rz[i].pt.x > 0 || Spr.spokojnie || !praca || !sw.indices.contains(i) || sw[i].osiadl || sw[i].j.x < 0.02 || zwiniety.cel > 0 { rz[i].pt.krok(d) }
        }
    }

    // Dopisany wiersz wchodzi, gdy zgaśnie światło, które na niego czekało, a krawędź zrobi mu miejsce. Nigdy nie stoi na niej ani na wierszu z „Cofnij”.
    private func maMiejsce(_ i: Int) -> Bool {
        guard let u = odp, let n = u.wiersze.firstIndex(where: { $0.contains { $0.partia == i + 1 } }), i > 0 ? zegary[i - 1] >= Tempo.rzad : !sw.contains(where: { $0.j.x > 0.1 }) else { return false }
        if stopka != nil { return odStopki - zwlokaStopki > Tempo.rzad * F(n) && F(n) - wierszyStopki.x < 0.35 }
        return od - zwloka > Tempo.rzad * F(n) && u.gora + u.y[n] < dol - (maCofke ? cofki[0].H : 0) - 15
    }
    // Koniec tego, co Sowa już napisała: tu świeci, że to nie wszystko. Po pełnym wierszu światło nie ma gdzie stanąć, a przy szybkiej odpowiedzi nawet nie zdąży się zapalić.
    private func koniecPisania() -> CGPoint? {
        guard pisana, let u = odp, let k = u.wiersze.last?.last, (stopka == nil ? od - zwloka : odStopki - zwlokaStopki) > 0.5, zegary.allSatisfy({ $0 > 0.4 }) else { return nil }
        let x = (u.punkty.last! ? 16 : 0) + k.x + szer(k.t, u.st, Uklad.waga(k.mocny)) + 13
        return x > u.W - 44 ? nil : stopka == nil ? CGPoint(x: u.L + x, y: u.gora + u.y.last!) : CGPoint(x: lewy + x, y: yStopki)
    }

    // Gdzie i jak świeci jeden świetlik.
    private enum Rola { case lata, siedzi(F, F, F), krazy(F, F, F), pisze(F, F, F), wUchu(F), gasnie }

    private func rola(_ i: Int, _ f: Faza?) -> Rola {
        if f == .mysli { return .lata }
        if f == .slychac { return i == 0 && maRobione && aRobione.cel > 0 ? .siedzi(Self.L + 5, yRobione.x, 0.72 + 0.12 * sin(T * 2.6)) : .gasnie }
        if let k = pisaneDo { return i == 0 ? .pisze(k.x, k.y, 0.9 + 0.12 * sin(T * 7)) : .gasnie }
        let robi = faza == .plan || faza == .robi
        if let stopka { // pod widgetem świeci jedno światło: to, co właśnie robi
            if i > 0 { return .gasnie }
            if odStopki <= zwlokaStopki, i >= sw.count || sw[i].j.x < 0.05 { return .gasnie } // zapala się razem ze słowami stopki, gdy krawędź zrobi jej miejsce
            if stopka == .mysli { return .krazy(lewy + 5, yStopki, 0.85) }
            if robi { return namysl || akcjaOd > 1.1 ? .krazy(lewy + 5, yStopki, 0.9) : .siedzi(lewy + 5, yStopki, 0.9) }
            return .gasnie
        }
        if f == .widget { if i == 0, let p = widget?.pisze { return .pisze(p.x, max(min(p.y, dol - 13), widget!.widacDo + 11), 0.9 + 0.12 * sin(T * 7)) }; return .gasnie } // jedzie na krawędzi, nie przed nią
        if f == .pyta, zgoda == 1, i == (maPlan ? max(0, krok) : 0) { return zgodaOd > 0.7 ? .krazy(Self.L + 5, 49, 0.95) : .siedzi(Self.L + 5, 49, 0.9) }
        guard robi, f == .plan || f == .robi, rz.indices.contains(i) else { return .gasnie }
        let r = rz[i], x = Self.L + 5, y = yRzedu(i)
        if krok < 0 { return planOd < 0.03 * F(i) && !Spr.spokojnie ? .lata : .siedzi(x, y, 0.42 + 0.9 * blysk(planOd - 0.03 * F(i))) }
        if r.pt.cel > 0 { return zwiniety.cel > 0 ? .gasnie : .siedzi(x, y, r.pt.x < 0.985 ? 0.95 : 0) }
        if i == krok { return namysl || sw[i].lata ? .krazy(x, y, 0.95) : .siedzi(x, y, 0.72 + 0.12 * sin(T * 2.6)) }
        // Czekające kroki przy zwijaniu gasną w wierszach i zapalają się w uchu: nie lecą przez całą wyspę.
        return zwiniety.cel > 0 ? .wUchu(swUchoX(i)) : .siedzi(x, y, 0.26 + 0.04 * sin(T * 1.7 + sw[i].f * 3))
    }

    private func tikSwiatel(_ d: F, _ f: Faza?) {
        let wierszy = wierszyPod
        pisaneDo = koniecPisania()
        let potrzeba = f == .mysli ? 4 : f == .slychac && maRobione && aRobione.cel > 0 || pisaneDo != nil || stopka == .mysli || (stopka == .robi || stopka == .plan) || widget?.pisze != nil && f == .widget ? 1 : 0
        if potrzeba > 0, !sw.contains(where: { $0.j.x > 0.02 || $0.j.cel > 0 }) {
            if f == .mysli { // światła podnoszą się z wypowiedzianych słów
                let dl = min(380, szer(wierszeMowy.last ?? "", 15, .regular))
                sw = (0..<4).map { i in Swietlik(Self.L + max(120, dl) * (0.12 + 0.25 * F(i)), 47 + wierszy, F(i) * 1.73 + 0.4) }
                patrz = 0; zmiana = 0.3
            } else if case .siedzi(let x, let y, _) = rola(0, f) { sw = [Swietlik(x, y, 0.4)] }
            else if case .pisze(let x, let y, _) = rola(0, f) { sw = [Swietlik(x, y, 0.4)]; czekaPisze = 9 }
            else if case .krazy(let x, let y, _) = rola(0, f) { sw = [Swietlik(x, y, 0.4)] }
        }
        if f == .mysli {
            if mysliOd > 6, sw.count < 6 { sw.append(Swietlik(60 * (sw.count == 4 ? -1 : 1), 60 + wierszy, F(sw.count) * 1.73 + 0.4)) } // długi namysł: więcej świateł
            zmiana -= d
            if zmiana < 0, !sw.isEmpty {
                zmiana = 0.62 + 0.36 * abs(sin(T * 2.3)); patrz = (patrz + (sw.count > 3 ? 3 : 1)) % max(1, sw.count)
                sw[patrz].b = 0; sw[patrz].w = sw[patrz].x.x > 0 ? -1 : 1
            }
        }
        for i in sw.indices {
            let r = rola(i, f)
            var s = sw[i]
            s.b += d
            let bl = blysk(s.b), fs = s.f
            func leci(_ x: F, _ y: F) {
                let margines = abs(s.y.x - y) > 22 && abs(s.x.x - x) < 16 // w pionie leci marginesem, a nie po słowach, które właśnie schodzą
                s.x.tempo((margines ? 0.12 : 0.30, 1)); s.y.tempo((0.30, 0.9)); s.x.cel = margines ? x - 13 : x; s.y.cel = y; s.naZiemi.cel = 1
            }
            func daleko(_ y: F) -> Bool { wUchu(s) && y > uchoY + 12 || abs(s.y.x - y) > 140 }
            // Światło, które stało na końcu zdania, nie leci przez jego słowa: gaśnie tam, gdzie było, i zapala się tam, gdzie jest teraz potrzebne.
            if case .pisze = r { s.pisze = true } else if s.pisze, s.j.x > 0.02 { s.j.o = 0.10; s.j.cel = 0; s.krok(d, T); sw[i] = s; continue } else { s.pisze = false }
            switch r {
            case .lata:
                // Każdy ma swój kawałek nieba i wisi w nim, jak prawdziwe świetliki. Co chwilę któryś zapala się, zanurza i podrywa, jak litera J.
                let n = F(max(1, sw.count - 1)), dom = miedzy(-150, 150, F((i * 2) % max(1, sw.count)) / n + (sw.count % 2 == 0 && i * 2 >= sw.count ? 1 / n : 0))
                let u = ogr(s.b / 0.62), J = s.b < 0.62 ? sin(u * .pi) : 0
                if s.start, s.j.x < 0.02 { s.x.skok(dom); s.y.skok(86 + wierszy) } // zgaszone zapala się od razu u siebie
                s.x.cel = dom + 30 * szmer(T * 0.9, fs) + s.w * 18 * J * u
                s.y.cel = 86 + wierszy + 9 * szmer(T * 1.2, fs + 9) + (u < 0.34 ? 7 * J : -13 * J)
                s.x.tempo((miedzy(0.80, 0.42, J), 0.86)); s.y.tempo((miedzy(0.70, 0.42, J), 0.86))
                s.j.o = 0.12; s.j.cel = 0.26 + 0.08 * sin(T * 1.9 + fs * 5) + 0.95 * bl; s.naZiemi.cel = 1; s.start = false; s.osiadl = false
            case .siedzi(let x, let y, _) where daleko(y), .krazy(let x, let y, _) where daleko(y): // przez całą wyspę nie leci: gaśnie tam, gdzie jest, i zapala się przy swoim kroku
                s.j.o = 0.10; s.j.cel = 0; if s.j.x < 0.03 { s.x.skok(x); s.y.skok(y) }
            case .siedzi(let x, let y, let j):
                if !s.start { s.start = true; if s.j.x > 0.1, abs(s.x.x - x) > 30, y > s.y.x - 12 { s.y.v -= 120 + 40 * sin(fs * 3) } } // podrywa się i siada łukiem, a w górę leci pod słowami, które schodzą
                if s.j.x < 0.02, !s.osiadl { s.x.skok(x); s.y.skok(y) } // zgaszone nie leci: zapala się na miejscu
                if hypot(s.x.x - x, s.y.x - y) < 1.6 { s.osiadl = true } else if hypot(s.x.x - x, s.y.x - y) > 14 { s.osiadl = false } // praca przeszła do stopki: światło leci tam, zamiast przeskoczyć
                if s.osiadl { s.x.skok(x); s.y.skok(y); s.naZiemi.cel = 0 } else { leci(x, y) } // osiadłe jedzie razem ze swoim wierszem
                s.j.o = j < 0.01 ? 0.14 : 0.16; s.j.cel = j + (j > 0.5 ? 0.45 * bl : 0)
            case .krazy(let x, let y, let j):
                // Myśli nad tym krokiem: światło krąży w miejscu, zamiast odlatywać nad tekst.
                let k = Spr.spokojnie ? 0 : 2 * .pi * T / 0.9, r: F = Spr.spokojnie ? 0 : 3.9
                s.osiadl = false; s.start = true; s.j.o = 0.16; s.j.cel = j
                if s.j.x < 0.02 { s.x.skok(x); s.y.skok(y) }
                if hypot(s.x.x - x, s.y.x - y) > 14 { leci(x, y) } else { s.x.tempo((0.10, 1)); s.y.tempo((0.10, 1)); s.x.cel = x + r * cos(k); s.y.cel = y + r * sin(k); s.naZiemi.cel = 0 }
            case .pisze(let x, let y, let j):
                // Wiersz, który właśnie doszedł, gasi światło, a ono zapala się pod nim, gdy Sowa pisze dalej: nie jedzie po literach i nie goni krawędzi.
                if hypot(s.x.x - x, s.y.x - y) > 4 { s.j.o = 0.07; s.j.cel = 0; if s.j.x < 0.04 { s.x.skok(x); s.y.skok(y); czekaPisze = 0 } }
                else { czekaPisze += d; s.x.cel = x; s.y.cel = y; s.j.o = 0.16; s.j.cel = czekaPisze > 0.12 ? j : 0 }
                s.x.tempo((0.20, 1)); s.y.tempo((0.20, 1)); s.naZiemi.cel = 0; s.slad.removeAll(keepingCapacity: true); s.start = true; s.osiadl = false
            case .wUchu(let x):
                let jest = abs(s.x.x - x) < 6 && abs(s.y.x - uchoY) < 3
                if !jest, s.j.x < 0.03 { s.x.skok(x); s.y.skok(uchoY) } else if jest { s.x.skok(x); s.y.skok(uchoY) }
                s.naZiemi.cel = 0; s.osiadl = false; s.j.o = 0.14; s.j.cel = jest && aZnaki.cel > 0 ? 0.28 : 0
            case .gasnie: s.j.o = 0.10; s.j.cel = 0 // zanim wejdą nowe słowa, po świetle nie ma już śladu
            }
            // Na słowach, które właśnie schodzą, nic się nie zapala, a światło, które stało na marginesie, nie rusza przez nie w poprzek.
            if gasnaSlowa { s.j.cel = s.j.x < 0.05 ? 0 : s.j.x < 0.35 ? min(s.j.cel, s.j.x) : s.j.cel }
            if stopka == nil, f == .robi || f == .plan, s.x.x > Self.L + 12, s.y.x > 37, s.y.x < 57 + wierszy, s.j.x < 0.35 { s.j.cel = min(s.j.cel, 0.3) } // zanim zejdzie ze słów, które zostają cytatem, też nie
            if case .lata = r, s.x.x < Self.L + 12, gasnaSlowa || s.y.x < 62 + wierszy { s.x.cel = s.x.x; s.y.tempo((0.16, 1)); s.y.cel = max(s.y.x, 70 + wierszy) } // najpierw w dół, pod miejsce na nowe słowa, a dopiero potem w bok
            s.krok(d, T)
            sw[i] = s
        }
        if !trwaPraca, f != .mysli, !sw.isEmpty, sw.allSatisfy({ $0.j.x < 0.004 && $0.j.cel == 0 }) { sw = [] }
    }
    private func swUchoX(_ i: Int) -> F { W.x / 2 - 24 - 13 * F(rz.count - 1 - i) }

    // Światło agenta nie leci w poprzek wyspy: gaśnie w uchu i zapala się w swoim wierszu.
    private func tikAgentow(_ d: F, _ k: Rzecz?) {
        let naLiscie = tresc == .skrzydla
        // Obok otwartego widgetu znaki zostają na swoim miejscu przy notchu: patrzysz na przepis i widzisz, ile zostało makaronowi. Dalej stoją już słupki głosu i iks.
        func przyWidgecie(_ x: F) -> Bool { naWierzchu == .widget && x < notch.width / 2 + 40 }
        var n = 0
        for i in agenci.indices {
            var a = agenci[i]
            let y = a.odchodzi ? a.wy.cel : Self.wierszX(n), x = a.odchodzi ? a.x.cel : uchoX(n)
            if a.wRzedzie != naLiscie, a.j.x < 0.04 { a.wRzedzie = naLiscie; a.x.skok(naLiscie ? -236 : x); a.y.skok(naLiscie ? y : uchoY) }
            if naLiscie, od > 0.01 { a.wy.cel = y } else { a.wy.skok(y) }
            a.x.cel = a.wRzedzie ? -236 : x; if a.wRzedzie { a.y.skok(a.wy.x) } else { a.y.cel = uchoY }
            if !a.odchodzi { n += 1 }
            let widac = !a.odchodzi && a.wRzedzie == naLiscie && (!zajeta || przyWidgecie(x)) && !panel && blisko < 0 && (naLiscie ? od > zwloka : !skrz)
            a.a.cel = a.odchodzi ? 0 : 1; a.j.o = 0.16
            let naZewnatrz = podglad.map { $0.naZewnatrz(a.nr, Double(T)) > 0.16 } ?? false // jego oko jeszcze nie wróciło
            a.j.cel = !widac || naZewnatrz || a.j.x < 0.08 && !naLiscie && zajete(x - 4, x + 4, .glos, .plan, .znaki, .przyciski, .skrzydla) ? 0 : a.pt.cel > 0 ? (naLiscie ? 0 : 0.30) : 0.78
            a.n.cel = k == .agent(i) || k == .agentX(i) ? 1 : 0; a.bl.cel = 0
            a.x.krok(d); a.y.krok(d); a.j.krok(d); a.bl.krok(d); a.pt.krok(d); a.n.krok(d); a.wy.krok(d); a.a.krok(d); a.krok.krok(d)
            if a.stan == "gotowe", !skrz, a.pt.x > 0.98 { a.odchodzi = true }
            agenci[i] = a
        }
        if agenci.contains(where: { $0.odchodzi && $0.a.x < 0.02 && $0.j.x < 0.02 }) { agenci.removeAll { $0.odchodzi && $0.a.x < 0.02 && $0.j.x < 0.02 } }
        var ucho = notch.width / 2 + 17 + 15 * F(n)
        for (i, q) in zywe.enumerated() {
            q.wRzedzie(d, wiersz: Self.wierszX(n + i), ucho: CGPoint(x: ucho + q.szerUcha / 2, y: uchoY), lista: naLiscie, rusza: od > 0.01,
                       widac: !panel && (!zajeta || q !== widget && przyWidgecie(ucho + q.szerUcha / 2)) && blisko < 0 && (naLiscie ? od > zwloka : !skrz) && (naLiscie || q.uj.x > 0.1 || !zajete(ucho, ucho + q.szerUcha, .glos, .plan, .agenci, .znaki, .przyciski, .skrzydla)), naj: k == .zywy(i) || k == .zywyX(i))
            ucho += q.szerUcha + 6
        }
        for q in gasnace { q.gasnij(d) }
        if !gasnace.isEmpty { gasnace.removeAll { q in q.uj.x < 0.01 || zywe.contains { $0 === q } } }
    }

    private func spojrzenie(_ f: Faza?) -> (F, F, F) {
        let lot: F = Self.pracaW / 2 - 34
        if let q = cofki.first, maCofke, f == nil || q.etap != .czeka {
            switch q.etap {
            case .czeka: return q.od < 1.2 ? (miedzy(-0.7, 0.8, gladko(q.od / 1.2)), 0.8, 0) : (0.85, 0.6, 0)
            case .cofa: return q.po < 0.5 ? (0.9, 0.6, 0) : (-0.4, 0.8, 0)
            case .mija: return q.po < 0.4 ? (0.6, 0.6, 0) : q.po < 1.4 ? (-0.55, 0.95, 0) : q.po < 1.9 ? (-0.2, 0.9 - ogr((q.po - 1.4) / 0.5), 0) : (0, 0, 0)
            }
        }
        func czyta() -> (F, F, F) { let q = czytanie?.chwila(Double(T), czeka: pisana); return q.map { (F($0.x * $0.sila), F($0.y * $0.sila), 0) } ?? (0, 0, 0) }
        switch f {
        case .slychac: return (miedzy(-0.7, 0.6, ogr(F(slowa.count) / 9)), 0.75, 0)
        case .mysli: if sw.indices.contains(patrz) { return (ogr(sw[patrz].x.x / lot, -1, 1), 0.85 + (sw[patrz].y.x - 86) / 40, 0) }
        case .plan, .robi:
            if krok < 0 { return (-0.75, ogr(0.4 + planOd * 0.5), 0) }
            if namysl || sw.indices.contains(krok) && sw[krok].lata { return (-0.5, 0.95, 0.20) } // patrzy na światło, które krąży przy kroku
            return (punktX.map { ogr($0 * 2 - 1, -1, 1) } ?? 0.4, 0.5, 0) // patrzy tam, gdzie właśnie klika
        case .odp: return czyta()
        case .pyta:
            if let zgoda { return zgoda == 1 ? (miedzy(0.7, -0.6, gladko(zgodaOd / 0.35)), 0.85, 0) : (-0.5, 0.8, 0) }
            if pytOd > 2.4, let punktX { return (ogr(punktX * 2 - 1, -1, 1), 0.7, 0) }
            let u = pytOd - 0.4; return u < 0 ? (-0.6, 0.8, 0) : u < 1.5 ? (miedzy(-0.6, 0.8, (u / 0.75).truncatingRemainder(dividingBy: 1)), 0.95, 0) : (0.1, 0.05, 0)
        case .widget:
            if stopka == .odp { let q = czyta(); if q.1 > 0 { return (q.0, 1, 0) } }
            if let stopka, stopka != .odp { return stopka == .slychac ? (miedzy(-0.7, 0.6, ogr(F(slowa.count) / 9)), 1, 0) : stopka == .mysli ? (-0.45, 1, 0.16) : (punktX.map { ogr($0 * 2 - 1, -1, 1) } ?? -0.3, 0.9, 0) }
            if jest, mysz.y < plyn.cel + 30, abs(mysz.x) < W.cel / 2 + 30, widgetOd > 1.0 { return (ogr((mysz.x - ox.x) / 230, -1, 1), ogr((mysz.y - dy - 16) / 70, -0.4, 1), widget?.obrot ?? 0) }
            if let widget { return (widget.wzrok.x, widget.wzrok.y, widget.obrot) }
        case .podglad: return (0.95, 0.75, 0)
        default: break
        }
        return (0, 0, 0)
    }

    // ---------- kiedy zegar może stanąć ----------

    // Schowana albo śpiąca Sowa wisi godzinami i nie może w tym czasie nic kosztować. Klatki lecą tylko wtedy, gdy coś się naprawdę rusza.
    var rusza: Bool { coRusza != nil }
    var coRusza: String? {
        if !schodzi.isEmpty { return "zejście" }
        if !gasnace.isEmpty || !aZnaki.stoi || aGuz.contains(where: { !$0.stoi }) { return "ucho" }
        if let p = podglad, !p.widac, p.wyszlo(0, Double(T), spokojnie: Spr.spokojnie) > 0.002 { return "oczy wracają" }
        if zajeta {
            if od < 0.9 || odStopki < 0.9 || zegary.contains(where: { $0 < 0.9 }), naWierzchu != nil { return "wejście" }
            switch naWierzchu {
            case .slychac, .mysli, .plan, .robi: return "praca"
            case .pyta: if pytOd < 9 || zgoda != nil || poziom > 0.01 { return "pytanie" }
            case .odp: if T < F(czytanie?.koniecRuchu ?? 0) { return "czyta" }
            case .widget:
                if widget?.zywy == true || widget?.pisze != nil || widget?.slucha == true && mikrofon.wl { return "widget" }
                if let stopka, stopka != .odp || T < F(czytanie?.koniecRuchu ?? 0) { return "praca" }
            case .podglad: if let p = podglad, p.rusza || Double(T) < p.ruchDo(Double(T)) { return "podgląd" }
            default: break
            }
            if maCofke { return "cofanie" }
        }
        if !potem.isEmpty { return "zgoda" }
        if wlecze || plik != nil || trzymaSuwak >= 0 || polyka > 0 || blask > 0 || mrug < 0.2 { return "gest" }
        if czeka > 0 || laska > 0 || luzPo > 0 || skrz && !panel && !nadWyspa { return "mysz" }
        if rozmowa.wl && (glosSowy > 0.01 || poziom > 0.01) || slucha { return "głos" }
        for (n, q) in [W, widac, oy, os, wUchu, odBrzegu, wx, wy, obr, zr, pow[0], pow[1], dz, pyta, ot, paszcza, iks, glos, okoK, pod, roz, cyt, aPod, aPaski, jasnoSlow, mglaTasmy, wierszyStopki, maleX, maleM, maleXS, odsun, najX, najM, najXS].enumerated() where !q.stoi { return "sprężyna \(n)" }
        for i in 0..<4 where !naj[i].stoi || !wc[i].stoi { return "przycisk" }
        if !plyn.stoi || !tasma.stoi || !sw.isEmpty { return "brzeg" }
        if panel, od < 0.9 || suwaki.contains(where: { !$0.v.stoi || !$0.guma.stoi || !$0.roz.stoi || $0.zegar >= 0 }) || (przelaczniki + jezyki).contains(where: { !$0.stoi }) || plany.contains(where: { !$0.a.stoi || !$0.y.stoi || !$0.n.stoi }) { return "ustawienia" }
        if agenci.contains(where: { !$0.x.stoi || !$0.y.stoi || !$0.j.stoi || !$0.bl.stoi || !$0.pt.stoi || !$0.a.stoi || !$0.wy.stoi || !$0.n.stoi || !$0.krok.stoi }) || zywe.contains(where: { $0.rusza }) { return "uszy" }
        return nil
    }
    // Światło, które tylko oddycha przy swoim kroku, wygląda tak samo przy 60 klatkach co przy 120, a kosztuje połowę.
    var spokojnyRuch: Bool {
        guard schodzi.isEmpty, naWierzchu == .robi || naWierzchu == .plan || naWierzchu == .pyta || naWierzchu == .mysli, od > 0.9, W.stoi, plyn.stoi else { return false }
        return rz.allSatisfy { $0.y.stoi && $0.t.stoi && $0.pod.stoi }
    }

    private func policzPobudke() {
        var kiedy: [F] = []
        if let zwinO { kiedy.append(zwinO + 0.01) }
        for q in zCzasem { if let po = q.pobudka(skrzWidac || widget === q) { kiedy.append(T + po) } }
        if let p = podglad, p.koniec == nil, naWierzchu == .podglad || ustepuje { kiedy.append(T + 1.0 / 8) }
        if widacOczy, !spi { kiedy.append(T + max(0.05, nast)) } // żywa Sowa mruga
        pobudka = kiedy.min()
    }

    // ---------- co z tego wynika dla okien ----------

    var widacOczy: Bool { widac.x > 0.5 && (zajeta || skrz || panel || pokazUcho || !agenci.isEmpty || !zywe.isEmpty || blisko >= 0) }

    // Gdzie okno łapie mysz. Przy pracy tylko górny pas: pod resztą wyspy Sowa sama klika w programy.
    var strefa: CGSize {
        if blisko > 0.15, !zajeta { return CGSize(width: W.cel, height: plyn.cel) }
        if zajeta {
            let cala = [.odp, .pyta, .widget].contains(naWierzchu) && stopka != .robi && stopka != .plan || maCofke
            return CGSize(width: W.cel, height: cala ? plyn.cel : notch.height)
        }
        if skrz || panel { return CGSize(width: W.cel, height: plyn.cel) }
        if !maNotch, widac.cel == 0 { return .zero } // leży tam pasek menu albo okno na cały ekran: kliknięcie należy do tego, co pod spodem
        return CGSize(width: W.cel, height: notch.height)
    }

    struct DlaCzytnika { let id: String, nazwa: String, rola: NSAccessibility.Role, pole: CGRect; var wartosc: Any? = nil, nacisnij: Rzecz? = nil, suwak: Int? = nil }

    // Przyciski są dla czytnika od razu, bez najeżdżania na notch. „Tak” i włączenie mikrofonu, kamery albo rozmowy da się tylko przeczytać: o tym
    // rozstrzyga człowiek głosem, kciukiem albo myszą, a przez dostępność klikają też programy.
    var dlaCzytnika: [DlaCzytnika] {
        var w: [DlaCzytnika] = []
        let skrzydla = skrzWidac, zapas = CGRect(x: -notch.width / 2, y: -dy, width: notch.width, height: notch.height)
        func pole(_ i: Int) -> CGRect { skrzydla ? CGRect(x: guz[i].x, y: Self.gy, width: guz[i].w, height: Self.gh) : zapas }
        for (i, q) in [("mikrofon", tr("Wycisz mikrofon Owlhands"), tr("Mikrofon Owlhands jest wyciszony")), ("kamera", tr("Wyłącz kamerę Owlhands"), tr("Kamera Owlhands jest wyłączona")),
                       ("rozmowa", tr("Skończ rozmowę na głos z Owlhands"), tr("Rozmowa na głos z Owlhands jest wyłączona"))].enumerated() {
            let tylkoCzlowiek = wlacza(.guz(i))
            w.append(.init(id: q.0, nazwa: tylkoCzlowiek ? q.2 : q.1, rola: tylkoCzlowiek ? .staticText : .button, pole: pole(i), nacisnij: tylkoCzlowiek ? nil : .guz(i)))
        }
        w.append(.init(id: "ustawienia", nazwa: panel ? tr("Zamknij ustawienia Owlhands") : tr("Ustawienia Owlhands"), rola: .button, pole: pole(3), nacisnij: .guz(3)))
        if panelWidac {
            for (i, s) in suwaki.enumerated() { w.append(.init(id: s.klucz, nazwa: s.nazwa, rola: .slider, pole: Self.tor.offsetBy(dx: 0, dy: Self.rzad(i) - 15), wartosc: s.opis(ogr(s.v.cel)), suwak: i)) }
            for (i, p) in przelaczniki.enumerated() { w.append(.init(id: p.klucz, nazwa: p.nazwa, rola: .checkBox, pole: CGRect(x: Self.przelX(i), y: Self.przelY - 19, width: Self.przelW(i), height: 38), wartosc: p.wl ? 1 : 0, nacisnij: wlacza(.przel(i)) ? nil : .przel(i))) }
            for (i, j) in jezyki.enumerated() { w.append(.init(id: "jezyk " + j.klucz, nazwa: j.nazwa, rola: .radioButton, pole: CGRect(x: Self.jezykX(i), y: Self.jezykY - 19, width: Self.jezykW, height: 38), wartosc: j.wl ? 1 : 0, nacisnij: .jezyk(i))) }
            for (i, q) in plany.enumerated() where !q.nie { w.append(.init(id: "plan\(q.nr)", nazwa: tr("Usuń z planu: {kiedy}, {co}", ["kiedy": q.kiedy, "co": q.co]), rola: .button, pole: CGRect(x: 208, y: q.y.cel - 18, width: 43, height: 36), nacisnij: .planX(i))) }
        }
        if skrzydla, !panel { for (i, a) in agenci.enumerated() where !a.odchodzi { w.append(.init(id: "agent\(a.nr)", nazwa: tr("Zatrzymaj: {nazwa}. {krok}", ["nazwa": a.nazwa, "krok": a.krok.t]), rola: .button, pole: CGRect(x: 206, y: a.wy.cel - 14, width: 45, height: 44), nacisnij: .agentX(i))) } }
        let bok = W.cel / 2, cala = CGRect(x: -bok, y: 32, width: W.cel, height: max(0, plyn.cel - dy - 32))
        func praca() -> String { rz.indices.contains(max(0, krok)) ? rz[max(0, krok)].t.t + (rz[max(0, krok)].pod.t.isEmpty ? "" : ". " + rz[max(0, krok)].pod.t) : "" }
        func zdanie(_ f: Faza?) -> String {
            switch f {
            case .odp: odp?.tekst ?? ""
            case .pyta: (pyt?.tekst ?? "") + (dymek.isEmpty ? "" : " " + dymek.joined(separator: " "))
            case .plan, .robi: praca()
            case .slychac, .mysli: maRobione ? uslyszane + ". " + robione.t : uslyszane
            case .widget: widget?.opis ?? ""
            case .przerwane: tr("Przerwane")
            default: ""
            }
        }
        let tekst = zdanie(naWierzchu)
        if !tekst.isEmpty { w.append(.init(id: "tekst", nazwa: tekst, rola: .staticText, pole: cala, wartosc: tekst)) }
        if let stopka, !zdanie(stopka).isEmpty { w.append(.init(id: "stopka", nazwa: zdanie(stopka), rola: .staticText, pole: CGRect(x: -bok, y: plyn.cel - dy - 34, width: W.cel, height: 34), wartosc: zdanie(stopka))) }
        if naWierzchu == .pyta, zgoda == nil { w.append(.init(id: "nie", nazwa: tr("Nie"), rola: .button, pole: guzNie, nacisnij: .nie)); w.append(.init(id: "tak", nazwa: tr("Tak"), rola: .staticText, pole: guzTak, wartosc: tr("Tak"))) }
        if naWierzchu == .widget { for q in widget?.guziki ?? [] { w.append(.init(id: "widget\(q.nr)", nazwa: q.napis, rola: .button, pole: q.pole, nacisnij: .widget(q.nr))) } }
        if maCofke, let q = cofki.first, q.etap == .czeka { w.append(.init(id: "cofnij", nazwa: q.guzik + ". " + q.tekst, rola: .button, pole: CGRect(x: cofkaR - q.w, y: cofkaY - 17, width: q.w, height: 34), nacisnij: .cofnij)) }
        if maXS { w.append(.init(id: "xs", nazwa: faza == .odp ? tr("Schowaj odpowiedź") : tr("Przerwij"), rola: .button, pole: CGRect(x: xStopki.x - 12, y: xStopki.y - 12, width: 24, height: 24), nacisnij: .xs)) }
        if maX { w.append(.init(id: "x", nazwa: naWierzchu != .widget && (trwaPraca || faza == .mysli) ? tr("Przerwij") : tr("Zamknij"), rola: .button, pole: CGRect(x: bok - 39, y: uchoY - 12, width: 24, height: 24), nacisnij: .x)) }
        return w
    }

    @discardableResult func przestaw(_ i: Int, _ o: CGFloat) -> Bool {
        oddajSuwak()
        guard !Self.chroni(suwaki[i], o) else { return false }
        let krok = suwaki[i].stopni.map { 1 / F($0 - 1) } ?? 0.1
        suwaki[i].v.cel = ogr(suwaki[i].v.cel + o * krok); suwaki[i].od = 0
        wyslij(["t": "ustaw", "co": suwaki[i].klucz, "v": Double((suwaki[i].v.cel * 1000).rounded() / 1000)])
        obudz()
        return true
    }
}
