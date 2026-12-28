// Język okienek i menu: polski, angielski albo hiszpański, wybrany tak samo jak w jezyk.py. Pilnuje tego testy/t_jezyk_start.py.
// Wspólny dla Owlhands.app i ikony na pasku (pasek/zbuduj.sh): obie działają bez Pythona, a tłumaczenia mają w swoich slowa.swift.
import Foundation

enum Jezyk: String, CaseIterable {
    case pl, en, es

    // Czytany za każdym razem od nowa: te programy działają całymi dniami, a język zmienia się w notchu. Próby podstawiają tu swój.
    static var teraz: () -> Jezyk = wybierz

    // Plik obok pamięci zapisuje tylko Owlhands. Gdy go nie ma: kto już jej używa, zostaje przy polskim, a nowa instalacja bierze język Maca.
    // Zmiennej OWLHANDS_JEZYK tu nie czytamy: ikona dziedziczy ją po Owlhands, która ją otworzyła, i nie zauważyłaby zmiany.
    static func wybierz() -> Jezyk {
        let katalog = zmienna("SOWA_PAMIEC_PLIK").map { URL(fileURLWithPath: $0).deletingLastPathComponent() }
            ?? URL(fileURLWithPath: NSHomeDirectory() + "/Library/Application Support/Sowa")
        if let t = try? String(contentsOf: katalog.appendingPathComponent("jezyk"), encoding: .utf8),
           let j = Jezyk(rawValue: t.trimmingCharacters(in: .whitespacesAndNewlines)) { return j }
        if FileManager.default.fileExists(atPath: katalog.appendingPathComponent("pamiec.db").path) { return .pl }
        let maca = zmienna("OWLHANDS_JEZYKI_MACA").map { $0.split(whereSeparator: \.isWhitespace).map(String.init) } ?? Locale.preferredLanguages
        return maca.lazy.compactMap { Jezyk(rawValue: String($0.prefix { $0 != "-" }).lowercased()) }.first ?? .en
    }

    private static func zmienna(_ nazwa: String) -> String? { getenv(nazwa).map { String(cString: $0) }.flatMap { $0.isEmpty ? nil : $0 } }
}

// Napis dla człowieka: po polsku w kodzie, z polami w klamrach, jak t() w jezyk.py. Czego nie ma w słowniku, zostaje po polsku.
func tr(_ pl: String, _ pola: [String: String] = [:]) -> String {
    let napis = switch Jezyk.teraz() { case .pl: pl; case .en: slowa[pl]?.en ?? pl; case .es: slowa[pl]?.es ?? pl }
    return pola.reduce(napis) { $0.replacingOccurrences(of: "{\($1.key)}", with: $1.value) }
}
