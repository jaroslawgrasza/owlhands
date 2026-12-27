// Testy reguł na dłoniach narysowanych z liczb. Uruchamia je t_gesty_reguly.py
import CoreGraphics
import Foundation

var zle = 0, dobrze = 0
func sprawdz(_ warunek: @autoclosure () -> Bool, _ co: String) {
    if warunek() { dobrze += 1 } else { zle += 1; print("ŹLE: \(co)") }
}

// ---------- dłoń z liczb ----------
// Wzorcowa dłoń: nadgarstek w (0, 0), palce w górę, wielkość 100 px.
func otwarta() -> Dlon {
    func palec(_ x: CGFloat, _ y: CGFloat, _ dx: CGFloat, _ dl: CGFloat) -> [CGPoint] {
        (0..<4).map { CGPoint(x: x + dx * CGFloat($0), y: y + dl * CGFloat($0)) }
    }
    return Dlon(nadgarstek: .zero, palce: [
        [CGPoint(x: -30, y: 25), CGPoint(x: -52, y: 50), CGPoint(x: -70, y: 72), CGPoint(x: -85, y: 92)],
        palec(-28, 96, -4, 28), palec(0, 100, 0, 31), palec(25, 94, 4, 28), palec(46, 82, 7, 22)])
}
// Pięść z boku z kciukiem w górę: czubki palców zawinięte z powrotem do dłoni.
func kciuk(gora: Bool) -> Dlon {
    var d = Dlon(nadgarstek: .zero, palce: [
        [CGPoint(x: 30, y: 30), CGPoint(x: 62, y: 58), CGPoint(x: 66, y: 95), CGPoint(x: 66, y: 130)],
        [CGPoint(x: 95, y: 32), CGPoint(x: 132, y: 25), CGPoint(x: 105, y: 10), CGPoint(x: 80, y: 14)],
        [CGPoint(x: 98, y: 8), CGPoint(x: 135, y: 0), CGPoint(x: 107, y: -12), CGPoint(x: 80, y: -8)],
        [CGPoint(x: 95, y: -15), CGPoint(x: 128, y: -22), CGPoint(x: 102, y: -34), CGPoint(x: 78, y: -28)],
        [CGPoint(x: 88, y: -36), CGPoint(x: 114, y: -44), CGPoint(x: 94, y: -54), CGPoint(x: 74, y: -46)]])
    if !gora { d = d.zmien { CGPoint(x: $0.x, y: -$0.y) } }
    return d
}
func palecWskazujacy() -> Dlon {
    var d = kciuk(gora: true)
    d.palce[0] = [CGPoint(x: 30, y: 20), CGPoint(x: 55, y: 25), CGPoint(x: 75, y: 15), CGPoint(x: 90, y: 5)]
    d.palce[1] = (0..<4).map { CGPoint(x: 95, y: 32 + 30 * CGFloat($0)) }
    return d
}
extension Dlon {
    func zmien(_ f: (CGPoint) -> CGPoint) -> Dlon { Dlon(nadgarstek: f(nadgarstek), palce: palce.map { $0.map(f) }, pewne: pewne) }
    func przesun(_ x: CGFloat, _ y: CGFloat = 0) -> Dlon { zmien { CGPoint(x: $0.x + x, y: $0.y + y) } }
    func skala(_ s: CGFloat) -> Dlon { zmien { CGPoint(x: $0.x * s, y: $0.y * s) } }
    func obroc(_ stopnie: CGFloat) -> Dlon { // dodatnie: czubki idą w lewo
        let a = stopnie * .pi / 180
        return zmien { CGPoint(x: $0.x * cos(a) - $0.y * sin(a), y: $0.x * sin(a) + $0.y * cos(a)) }
    }
}
// Odtwarza ruch klatka po klatce i oddaje same rozpoznane gesty (bez „prawie”, chyba że poproszono).
func film(_ s: Double, fps: Double = 15, prawie: Bool = false, dlugie: Bool = false, _ klatka: (Double) -> [Dlon]) -> [Znak] {
    var sl = Sledzenie(), wynik = [Znak]()
    for i in 0...Int(s * fps) { let t = Double(i) / fps; wynik += sl.klatka(t, klatka(t)) }
    return wynik.filter { $0.prawie == prawie && (dlugie || !$0.dlugi) }   // drugi meldunek tej samej dłoni tylko na życzenie
}
func fala(_ t: Double, _ hz: Double) -> CGFloat { CGFloat(sin(t * 2 * .pi * hz)) }

// ---------- ułożenie ----------
sprawdz(abs(otwarta().rozmiar - 100) < 15, "wielkość dłoni to odległość nadgarstka od nasady środkowego palca")
sprawdz(otwarta().ulozenie == .dlon, "otwarta dłoń")
sprawdz(otwarta().skala(0.3).przesun(500, 300).ulozenie == .dlon, "mała otwarta dłoń w innym miejscu kadru")
sprawdz(otwarta().obroc(25).ulozenie == .dlon, "lekko przechylona dłoń dalej jest otwarta")
sprawdz(otwarta().obroc(90).ulozenie == nil, "dłoń wyciągnięta w bok to nie stop")
sprawdz(otwarta().obroc(180).ulozenie == nil, "dłoń opuszczona palcami w dół to nie stop")
sprawdz(kciuk(gora: true).ulozenie == .kciukGora, "kciuk w górę")
sprawdz(kciuk(gora: false).ulozenie == .kciukDol, "kciuk w dół")
sprawdz(kciuk(gora: true).obroc(80).ulozenie == nil, "kciuk w bok nie znaczy ani tak, ani nie")
sprawdz(palecWskazujacy().ulozenie == nil, "palec wskazujący to nie gest")
var niepewna = otwarta(); niepewna.pewne[2] = false
sprawdz(niepewna.ulozenie == nil, "gdy jednego palca nie widać, nie zgadujemy, że dłoń jest otwarta")

// ---------- przytrzymanie ----------
let stop = film(2) { _ in [otwarta()] }
sprawdz(stop.map(\.gest) == [.dlon], "przytrzymana dłoń daje jeden stop, a nie serię: \(stop.map(\.gest))")
sprawdz(stop.first.map { $0.czas >= 0.5 && $0.czas < 0.7 } == true, "stop przychodzi po pół sekundy: \(stop.first?.czas ?? -1)")
sprawdz(film(2) { $0 < 0.35 ? [otwarta()] : [] }.isEmpty, "dłoń mignięta krócej niż pół sekundy to nic")
sprawdz(film(2, prawie: true) { $0 < 0.4 ? [otwarta()] : [] }.map(\.gest) == [.dlon], "krótko pokazana dłoń trafia do dziennika jako prawie")
sprawdz(film(2) { t in Int(t * 15) % 5 == 4 ? [] : [otwarta()] }.map(\.gest) == [.dlon], "pojedyncza zgubiona klatka nie przerywa przytrzymania")
sprawdz(film(4) { t in t < 1 || t > 2.2 ? [otwarta()] : [] }.map(\.gest) == [.dlon, .dlon], "po opuszczeniu ręki drugi raz się liczy")
sprawdz(film(1.2) { t in [otwarta().przesun(CGFloat(t) * 300)] }.isEmpty, "dłoń w ruchu to nie stop")
sprawdz(film(2) { _ in [kciuk(gora: true)] }.map(\.gest) == [.kciukGora], "przytrzymany kciuk w górę")
sprawdz(film(2) { _ in [kciuk(gora: false)] }.map(\.gest) == [.kciukDol], "przytrzymany kciuk w dół")
let trzymana = film(4, dlugie: true) { _ in [otwarta()] }
sprawdz(trzymana.map(\.dlugi) == [false, true] && abs(trzymana[1].czas - 1.2) < 0.1, "nieruchoma dłoń melduje się drugi raz po 1,2 s i na tym koniec: \(trzymana)")
sprawdz(film(1.1, dlugie: true) { _ in [otwarta()] }.count == 1, "krócej trzymana melduje się raz")
let ruszona = film(3, dlugie: true) { t in [otwarta().przesun(t < 0.8 ? 0 : 60)] }
sprawdz(ruszona.count == 2 && ruszona[1].czas > 1.95, "przesunięta liczy bezruch od nowa: \(ruszona.map(\.czas))")
sprawdz(film(3, dlugie: true) { t in [otwarta().przesun(t < 0.6 ? 0 : CGFloat(t) * 90)] }.count == 1, "dłoń, która po pierwszym meldunku dalej gestykuluje, drugiego nie daje")
sprawdz(film(4, dlugie: true) { t in t < 1.6 ? [otwarta().przesun(fala(t, 2) * 80)] : [otwarta()] }.map(\.gest) == [.machniecie], "dłoń zatrzymana po machaniu nie daje też długiego meldunku")
sprawdz(film(4, dlugie: true) { _ in [kciuk(gora: true)] }.map(\.gest) == [.kciukGora], "kciuk melduje się raz, choćby stał długo")

// ---------- machanie ----------
for hz in [1.2, 2.0, 3.0] {
    sprawdz(film(2.5) { t in [otwarta().przesun(fala(t, hz) * 80)] }.map(\.gest) == [.machniecie], "machanie całą ręką \(hz) Hz")
    sprawdz(film(2.5) { t in [otwarta().obroc(fala(t, hz) * 25)] }.map(\.gest) == [.machniecie], "machanie z nadgarstka \(hz) Hz")
}
// Tak macha się naprawdę: krótko, dwa razy tam i z powrotem. Trzy zwroty łapały na nagraniu co trzecie takie machnięcie.
for hz in [1.0, 1.5, 2.5] {
    sprawdz(film(2 / hz) { t in [otwarta().przesun(fala(t, hz) * 60)] }.map(\.gest).contains(.machniecie), "krótkie machnięcie, dwa razy w obie strony, \(hz) Hz")
}
sprawdz(film(2) { t in // w środku ruchu dłoń się rozmywa i nie widać palców, ostre są tylko końce
    let x = fala(t, 1.1); return abs(x) > 0.8 ? [otwarta().przesun(x * 80)] : []
}.map(\.gest) == [.machniecie], "machnięcie widziane tylko na końcach ruchu")
sprawdz(film(2.5) { t in [otwarta().przesun(fala(t, 1.5) * 60, fala(t, 1.5) * 90)] }.allSatisfy { $0.gest != .machniecie }, "gestykulacja na ukos to nie machanie")
sprawdz(film(3) { t in [otwarta().przesun(fala(t, 0.5) * 100)] }.allSatisfy { $0.gest != .machniecie }, "powolne przenoszenie ręki tam i z powrotem to nie machanie")
sprawdz(film(3) { t in t < 1.6 ? [otwarta().przesun(fala(t, 2) * 80)] : [otwarta()] }.map(\.gest) == [.machniecie], "dłoń zatrzymana po machaniu to nie stop")
sprawdz(film(2.5) { t in [otwarta().przesun(CGFloat(min(t, 1)) * 400)] }.allSatisfy { $0.gest != .machniecie }, "jedno przesunięcie to nie machanie")
sprawdz(film(2.5) { t in [otwarta().przesun(CGFloat(sin(min(t, 1) * .pi)) * 200)] }.allSatisfy { $0.gest != .machniecie }, "raz tam i z powrotem to nie machanie")
sprawdz(film(2.5) { t in [otwarta().przesun(fala(t, 6) * 8)] }.map(\.gest) == [.dlon], "drżąca ręka to stop, a nie machanie")
sprawdz(film(2.5) { t in [otwarta().obroc(180).przesun(fala(t, 2) * 80)] }.isEmpty, "ręka machająca palcami w dół (chodzenie) to nic")
sprawdz(film(2.5) { t in [kciuk(gora: true).przesun(fala(t, 2) * 80)] }.allSatisfy { $0.gest != .machniecie }, "machanie pięścią to nie machnięcie")
sprawdz(film(2.5) { t in [otwarta().przesun(0, fala(t, 2) * 80)] }.allSatisfy { $0.gest != .machniecie }, "ruch góra-dół to nie machanie")
sprawdz(film(5) { t in [otwarta().przesun(fala(t, 0.4) * 120)] }.allSatisfy { $0.gest != .machniecie }, "bardzo wolne kołysanie to nie machanie")
// To był błąd pierwszej próby: przeskakiwanie między dwiema dłońmi wyglądało jak machanie.
let dwie = film(3) { t in let d = [otwarta(), otwarta().przesun(500)]; return Int(t * 15) % 2 == 0 ? d : d.reversed() }
sprawdz(dwie.map(\.gest) == [.dlon, .dlon], "dwie nieruchome dłonie w zmiennej kolejności to nie machanie: \(dwie.map(\.gest))")
sprawdz(film(3) { t in Int(t * 15) % 2 == 0 ? [otwarta()] : [otwarta().przesun(500)] }.allSatisfy { $0.gest != .machniecie }, "dłonie znikające na zmianę to nie machanie")

// ---------- tempo ----------
var tempo = Tempo(); var wziete = 0
for i in 0..<60 where tempo.bierz(Double(i) / 30) { wziete += 1 }
sprawdz((9...11).contains(wziete), "bez dłoni ok. 5 klatek na sekundę: \(wziete) w 2 s")
wziete = 0
for i in 60..<120 { let t = Double(i) / 30; tempo.bylaDlon(t); if tempo.bierz(t) { wziete += 1 } }
sprawdz((29...31).contains(wziete), "z dłonią 15 klatek na sekundę: \(wziete) w 2 s")

// ---------- ręka, z której nic nie wyszło ----------
func reszta(_ s: Double, _ klatka: (Double) -> [Dlon]) -> [Reka] {
    var sl = Sledzenie(), wynik = [Reka]()
    for i in 0...Int(s * 15) { let t = Double(i) / 15; _ = sl.klatka(t, klatka(t)); wynik += sl.odeszly; }
    return wynik
}
let polowa = reszta(3) { t in t < 1.5 ? [otwarta().przesun(CGFloat(sin(min(t, 1) * .pi)) * 200)] : [] }
sprawdz(polowa.count == 1 && polowa[0].zwroty == 1 && polowa[0].rozmach > 1.5 && polowa[0].klatek > 15, "nieudane machnięcie zostawia liczby: \(polowa)")
sprawdz(reszta(3) { t in t < 1.5 ? [otwarta()] : [] }.isEmpty, "po udanym geście ich nie ma")
sprawdz(reszta(3) { t in t < 0.4 ? [otwarta().przesun(CGFloat(t) * 300)] : [] }.isEmpty, "mignięcie ręki też nie")

print(zle == 0 ? "Wszystko dobrze: \(dobrze)" : "Źle: \(zle), dobrze: \(dobrze)")
exit(zle == 0 ? 0 : 1)
