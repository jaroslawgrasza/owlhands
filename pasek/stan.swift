// Co ikona wie o Sowie i co z tego wynika. Same decyzje, bez okien, gniazd i zegarów, więc --sprawdz przechodzi przez wszystkie.
// Sowa działa z Sowa.app albo z terminala. O tej drugiej wiadomo tylko z gniazda, dlatego „działa” składa się z kilku oznak życia.
import Foundation

enum Pozycja: String, CaseIterable { case mikrofon, ustawienia, ponownie, zasilanie, logowanie }

struct Stan {
    enum Faza: Equatable { case spokoj, wstaje, konczy(potem: Bool) }   // potem: gdy się skończy, włącza się na nowo
    enum Wyglad: String, CaseIterable { case czuwa, wyciszona, przymknieta, wylaczona }
    enum Kto { case program, proces }                                   // Sowa.app albo sam Python, gdy Sowa działa bez niej
    enum Czas { case start, koniec, przymus }

    enum Zdarzenie {
        case program(Bool), proces(Bool), lacze(Bool), mikrofon(Bool)
        case otwarta(blad: String?)                                     // odpowiedź systemu na prośbę o otwarcie
        case odezwalaSie                                                // Sowa.app sama pokazała już swoje okienko
        case wlacz(czlowiek: Bool), wylacz, ponownie(czlowiek: Bool)
        case minelo                                                     // czas na bieżący krok
    }
    enum Krok: Equatable { case czekaj(Czas?), otworz, popros(Kto), zmus(Kto), komunikat(String) }

    static var nieWstala: String { tr("Nie udało się włączyć Owlhands.") }
    static var nieMaJej: String { tr("Nie można znaleźć aplikacji „Owlhands”.") }

    private(set) var faza = Faza.spokoj, lacze = false, mikrofon = true
    private var program = false, proces = false, otwieram = false
    private var czlowiek = false, odezwalaSie = false
    private var kogo: Kto?, zmuszam = false

    var jest: Bool { program || proces || lacze || otwieram }
    var zajeta: Bool { otwieram || faza == .konczy(potem: true) || faza == .konczy(potem: false) }

    mutating func przyjmij(_ z: Zdarzenie) -> [Krok] {
        switch z {
        case .program(let t): program = t
        case .proces(let t): proces = t
        case .lacze(let t): lacze = t
        case .mikrofon(let t): mikrofon = t
        case .odezwalaSie: odezwalaSie = true
        case .otwarta(let blad):
            otwieram = false
            if let blad, faza == .wstaje, !jest { return porazka(blad) }
        case .wlacz(let c):
            guard faza == .spokoj, !jest else { return [] }
            return start(c)
        case .ponownie(let c):
            guard faza == .spokoj, jest else { return [] }
            czlowiek = c
            return koniec(potem: true)
        case .wylacz:
            guard jest else { return [] }
            if faza == .konczy(potem: true) { faza = .konczy(potem: false) }   // rozmyślił się: już się zamyka, tylko nie wróci
            if faza == .konczy(potem: false) { return [] }
            return koniec(potem: false)
        case .minelo: return minelo()
        }
        return dalej()
    }

    private mutating func start(_ c: Bool) -> [Krok] {
        (faza, otwieram, czlowiek, odezwalaSie) = (.wstaje, true, c, false)
        return [.czekaj(.start), .otworz]
    }

    private mutating func koniec(potem: Bool) -> [Krok] {
        (faza, kogo, zmuszam) = (.konczy(potem: potem), nil, false)
        let kroki = dalej()
        return kroki.isEmpty ? [.czekaj(.koniec)] : kroki               // system jeszcze otwiera Sowa.app: zamkniemy ją, gdy się pojawi
    }

    // Po każdej nowinie: czy bieżący krok właśnie się skończył.
    private mutating func dalej() -> [Krok] {
        switch faza {
        case .spokoj: return []
        case .wstaje:
            if lacze { faza = .spokoj; return [.czekaj(nil)] }
            return jest ? [] : porazka(Self.nieWstala)
        case .konczy(let potem):
            guard jest else {
                if potem { return start(czlowiek) }
                faza = .spokoj
                return [.czekaj(nil)]
            }
            // Najpierw program: sam porządnie kończy Pythona. Samą Sowę prosimy, dopiero gdy programu nie ma, a ona dalej żyje.
            let teraz: Kto? = program ? .program : proces || lacze ? .proces : nil
            guard teraz != kogo else { return [] }
            (kogo, zmuszam) = (teraz, false)
            return [.czekaj(.koniec)] + (teraz.map { [.popros($0)] } ?? [])
        }
    }

    private mutating func minelo() -> [Krok] {
        switch faza {
        case .spokoj: return []
        case .wstaje:   // żyje, ale się nie odzywa: czeka na zgodę albo długo się zbiera. Da się ją stąd wyłączyć i uruchomić ponownie.
            faza = .spokoj
            return []
        case .konczy:
            if let kogo, !zmuszam { zmuszam = true; return [.czekaj(.przymus), .zmus(kogo)] }
            (faza, otwieram) = (.spokoj, false)
            return []
        }
    }

    // Okienko widzi tylko ten, kto przed chwilą sam kliknął, i tylko gdy Sowa.app nie powiedziała już tego samego.
    private mutating func porazka(_ czemu: String) -> [Krok] {
        faza = .spokoj
        return [.czekaj(nil)] + (czlowiek && !odezwalaSie ? [.komunikat(czemu)] : [])
    }

    // ---------- co widać ----------

    var wyglad: Wyglad {
        if !jest { return .wylaczona }
        if faza != .spokoj || !lacze { return .przymknieta }
        return mikrofon ? .czuwa : .wyciszona
    }

    var opis: String {
        switch (wyglad, faza) {
        case (.wylaczona, _): tr("Owlhands, wyłączona")
        case (.czuwa, _): tr("Owlhands, mikrofon włączony")
        case (.wyciszona, _): tr("Owlhands, mikrofon wyciszony")
        case (_, .konczy(potem: false)): tr("Owlhands, wyłącza się")
        case (_, .konczy(potem: true)): tr("Owlhands, uruchamia się ponownie")
        default: tr("Owlhands, budzi się")
        }
    }

    func tytul(_ p: Pozycja) -> String {
        switch p {
        case .mikrofon: mikrofon ? tr("Wycisz mikrofon") : tr("Włącz mikrofon")
        case .ustawienia: tr("Ustawienia…")
        case .ponownie: tr("Uruchom ponownie")
        case .zasilanie: jest ? tr("Wyłącz Owlhands") : tr("Włącz Owlhands")
        case .logowanie: tr("Otwieraj przy logowaniu")
        }
    }

    func czynna(_ p: Pozycja) -> Bool {
        switch p {
        case .mikrofon, .ustawienia: faza == .spokoj && lacze
        case .ponownie: faza == .spokoj && jest
        case .zasilanie: faza != .konczy(potem: false)
        case .logowanie: true
        }
    }

    // Linia z gniazda: {"t":"stan","mikrofon":true,"pid":123}. Obca albo uszkodzona niczego nie zmienia.
    static func mikrofon(z linia: Data) -> Bool? {
        guard let w = try? JSONSerialization.jsonObject(with: linia) as? [String: Any], w["t"] as? String == "stan" else { return nil }
        return w["mikrofon"] as? Bool
    }

    // ---------- skąd ten start ----------

    enum Poczatek: Equatable { case ikona(zSowa: Bool), samaSowa, nic }

    // Kto wyciągnął ikonę z paska, ten jej nie chce, więc Sowa jej nie przywraca. Otwarta ręcznie wraca. Przy logowaniu chodzi o Sowę:
    // wstaje także wtedy, gdy ikony ma nie być.
    static func poczatek(uruchamiaSowa: Bool, logowanie: Bool, wyciagnieta: Bool) -> Poczatek {
        if uruchamiaSowa { return wyciagnieta ? .nic : .ikona(zSowa: false) }
        if logowanie { return wyciagnieta ? .samaSowa : .ikona(zSowa: true) }
        return .ikona(zSowa: false)
    }
}
