// Wypowiedzi Sowy czekające na głośnik. Omnio przysyła je szybciej, niż da się je powiedzieć, i musi wiedzieć, ile z nich naprawdę było słychać:
// inaczej po przerwaniu powtarza to, co już padło. Dlatego liczymy próbki oddane głośnikowi, a nie odebrane z sieci.

import Foundation
import os

final class Kolejka: @unchecked Sendable {
    static let probkowanie = 24000.0
    static let zapas = Int(0.25 * probkowanie)     // tyle dźwięku musi czekać, zanim ruszy, żeby sieć nie rwała słów
    static let zanik = Int(0.03 * probkowanie)     // urwany w pół fali głos trzaska, więc gaśnie przez 30 ms

    struct Meldunek: Equatable { let nr: Int; let s: Double; let koniec: Bool }

    private struct Wypowiedz {
        let nr: Int
        var kawalki: [[Float]] = []
        var ktory = 0, wKawalku = 0                // skąd czyta głośnik; zagrane kawałki zostają na miejscu, bo wątek dźwięku nie ma zwalniać pamięci
        var ma = 0, zagrane = 0
        var gra = false, cala = false
        var gasnie: Int?                           // ile próbek zaniku zostało
        var skonczona = false
        var meldunek = -Double.infinity
    }

    private let stan = OSAllocatedUnfairLock(initialState: (lista: [Wypowiedz](), glosnosc: Float(0)))

    func dodaj(_ nr: Int, _ probki: [Float]) {
        stan.withLock { s in
            if !s.lista.contains(where: { $0.nr == nr }) {
                s.lista.append(Wypowiedz(nr: nr))
                s.lista.sort { $0.nr < $1.nr }
            }
            guard let i = s.lista.firstIndex(where: { $0.nr == nr }), s.lista[i].gasnie == nil, !s.lista[i].skonczona, !probki.isEmpty else { return }
            s.lista[i].kawalki.append(probki)
            s.lista[i].ma += probki.count
        }
    }

    // Więcej już nie przyjdzie.
    func domknij(_ nr: Int) {
        stan.withLock { s in
            guard let i = s.lista.firstIndex(where: { $0.nr == nr }) else { return }
            s.lista[i].cala = true
        }
    }

    // Bez numeru: wszystko, co gra i co czeka.
    func przerwij(_ nr: Int? = nil) {
        stan.withLock { s in
            for i in s.lista.indices where (nr == nil || s.lista[i].nr == nr) && !s.lista[i].skonczona {
                if s.lista[i].gra { s.lista[i].gasnie = s.lista[i].gasnie ?? Self.zanik } else { s.lista[i].skonczona = true }
            }
        }
    }

    // Wątek dźwięku: wypełnia bufor głośnika tym, co jest, a resztę ciszą.
    func graj(_ cel: UnsafeMutableBufferPointer<Float>) {
        stan.withLockUnchecked { s in
            var n = 0, suma: Float = 0
            petla: while n < cel.count, let i = s.lista.firstIndex(where: { !$0.skonczona }) {
                if !s.lista[i].gra {
                    guard s.lista[i].ma >= Self.zapas || s.lista[i].cala else { break }
                    s.lista[i].gra = true
                }
                while n < cel.count {
                    if s.lista[i].gasnie == 0 { s.lista[i].skonczona = true; continue petla }
                    guard s.lista[i].ktory < s.lista[i].kawalki.count else {
                        if s.lista[i].cala || s.lista[i].gasnie != nil { s.lista[i].skonczona = true; continue petla }
                        break petla                // sieć nie nadąża: cisza, aż coś dojdzie
                    }
                    var x = s.lista[i].kawalki[s.lista[i].ktory][s.lista[i].wKawalku]
                    s.lista[i].wKawalku += 1
                    if s.lista[i].wKawalku == s.lista[i].kawalki[s.lista[i].ktory].count { s.lista[i].ktory += 1; s.lista[i].wKawalku = 0 }
                    if let g = s.lista[i].gasnie { x *= Float(g) / Float(Self.zanik); s.lista[i].gasnie = g - 1 }
                    s.lista[i].zagrane += 1
                    cel[n] = x
                    suma += x * x
                    n += 1
                }
            }
            for k in n..<cel.count { cel[k] = 0 }
            s.glosnosc = cel.isEmpty ? 0 : (suma / Float(cel.count)).squareRoot()
        }
    }

    var glosnosc: Float { stan.withLock { $0.glosnosc } }
    var gra: Bool { stan.withLock { $0.lista.contains { $0.gra && !$0.skonczona } } }

    // Co powiedzieć Omnio: o grającej co ćwierć sekundy, o skończonej raz.
    func meldunki(_ teraz: Double) -> [Meldunek] {
        stan.withLock { s in
            var wynik: [Meldunek] = []
            for i in s.lista.indices where s.lista[i].skonczona || s.lista[i].gra && teraz - s.lista[i].meldunek >= 0.25 {
                s.lista[i].meldunek = teraz
                wynik.append(Meldunek(nr: s.lista[i].nr, s: Double(s.lista[i].zagrane) / Self.probkowanie, koniec: s.lista[i].skonczona))
            }
            s.lista.removeAll { $0.skonczona }
            return wynik
        }
    }
}

// ---------- testy bez dźwięku: rozmawia --sprawdz ----------

func sprawdzKolejke() -> Bool {
    var bledy = 0
    func sprawdz(_ warunek: Bool, _ opis: String) { print("\(warunek ? "PASS" : "FAIL") \(opis)"); if !warunek { bledy += 1 } }
    func graj(_ k: Kolejka, _ n: Int) -> [Float] {
        var b = [Float](repeating: 9, count: n)
        b.withUnsafeMutableBufferPointer { k.graj($0) }
        return b
    }
    let z = Kolejka.zapas
    var k = Kolejka()
    k.dodaj(3, [Float](repeating: 0.5, count: z - 1))
    sprawdz(graj(k, 100).allSatisfy { $0 == 0 } && !k.gra && k.meldunki(0).isEmpty, "czeka, aż uzbiera się zapas")
    k.dodaj(3, [0.5])
    sprawdz(graj(k, 100).allSatisfy { $0 == 0.5 } && k.gra && abs(k.glosnosc - 0.5) < 0.001, "z zapasem rusza i wiadomo, jak głośno")
    sprawdz(k.meldunki(1) == [.init(nr: 3, s: 100.0 / 24000, koniec: false)] && k.meldunki(1.1).isEmpty && k.meldunki(1.25).count == 1, "melduje co ćwierć sekundy")
    let reszta = graj(k, z)
    sprawdz(reszta[z - 101] == 0.5 && reszta[z - 100] == 0 && k.gra && !k.meldunki(2).contains { $0.koniec }, "gdy sieć nie nadąża, jest cicho, ale to nie koniec")
    k.dodaj(3, [Float](repeating: 0.25, count: 50)); k.domknij(3)
    k.dodaj(5, [Float](repeating: -0.5, count: 10)); k.domknij(5)
    let styk = graj(k, 80)
    sprawdz(styk[49] == 0.25 && styk[50] == -0.5 && styk[59] == -0.5 && styk[60] == 0, "następna wypowiedź wchodzi bez przerwy, a krótka nie czeka na zapas")
    sprawdz(k.meldunki(2.01) == [.init(nr: 3, s: Double(z + 50) / 24000, koniec: true), .init(nr: 5, s: 10.0 / 24000, koniec: true)] && k.meldunki(9).isEmpty, "koniec melduje raz")

    k = Kolejka()
    k.dodaj(8, [Float](repeating: 0.1, count: z)); k.dodaj(7, [Float](repeating: 0.8, count: 2 * z)); k.domknij(7)
    sprawdz(graj(k, 10)[0] == 0.8, "gra po numerach, nie po kolei przyjścia")
    k.przerwij(7)
    let gasnie = graj(k, Kolejka.zanik + 20)
    sprawdz(zip(gasnie, gasnie.dropFirst()).prefix(Kolejka.zanik - 1).allSatisfy { $0 >= $1 } && gasnie[0] == 0.8 && gasnie[Kolejka.zanik - 1] < 0.002, "przerwana gaśnie, a nie trzaska")
    sprawdz(gasnie[Kolejka.zanik] == 0.1, "przerwanie jednej nie rusza następnej")
    k.dodaj(7, [1, 1, 1])
    sprawdz(k.meldunki(1).first == .init(nr: 7, s: Double(10 + Kolejka.zanik) / 24000, koniec: true), "melduje to, co było słychać, razem z zanikiem")
    k.dodaj(9, [Float](repeating: 0.3, count: z))
    k.przerwij()
    _ = graj(k, 2 * Kolejka.zanik); _ = graj(k, 10)
    sprawdz(k.meldunki(2).filter(\.koniec).map(\.nr) == [8, 9] && !k.gra && k.glosnosc == 0, "bez numeru milknie wszystko, także to, co czekało")
    return bledy == 0
}
