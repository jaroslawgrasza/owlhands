// Oczy Sowy na pasku menu: te same co w notchu (struct Oczy w wyspa.swift) i na ikonie programu, uproszczone do kilkunastu punktów.
// Pasek daje jeden kolor, więc źrenica jest dziurą. Błysku w oku nie ma: przy tej wielkości robił z oczu obrączki.
import AppKit

extension Stan.Wyglad {
    var powieka: CGFloat { switch self { case .czuwa, .wylaczona: 0; case .przymknieta: 0.5; case .wyciszona: 1 } }
}

enum Oczy {
    static let pole = CGSize(width: 21, height: 18), mrugniecie = 0.22
    private static let gora: CGFloat = 4   // oczy leżą na środku paska jak sąsiednie ikony, a dziób zwisa pod nimi

    // Kształt oka z notcha wpisany w kwadrat 10 na 10 punktów. Skraje oczu i źrenic wypadają na całych punktach, więc są ostre także przy 1x.
    private static func oko(_ strona: CGFloat) -> CGPath {
        let p = CGMutablePath()
        p.move(to: CGPoint(x: -5.7, y: -2.7))
        p.addCurve(to: CGPoint(x: 5.65, y: -5.7), control1: CGPoint(x: -2.6, y: -5.2), control2: CGPoint(x: 2, y: -5.7))
        p.addCurve(to: CGPoint(x: 0, y: 5.8), control1: CGPoint(x: 6.6, y: 1.2), control2: CGPoint(x: 4.65, y: 5.8))
        p.addCurve(to: CGPoint(x: -5.7, y: -2.7), control1: CGPoint(x: -4.1, y: 5.8), control2: CGPoint(x: -6.2, y: 2.5))
        p.closeSubpath()
        let b = p.boundingBoxOfPath
        var t = CGAffineTransform(translationX: pole.width / 2, y: gora).scaledBy(x: strona, y: 1).translatedBy(x: 0.5, y: 0)
            .scaledBy(x: 10 / b.width, y: 10 / b.height).translatedBy(x: -b.minX, y: -b.minY)
        return p.copy(using: &t)!
    }

    // powieka: 0 patrzy, 1 śpi. Do połowy oka schodzi prosto, a potem wygina się razem z jego dolnym brzegiem, jak w notchu.
    static func narysuj(w c: CGContext, powieka u: CGFloat) {
        let brzeg = gora + 5 * min(1, 2 * u), srodek = brzeg + 2.6 * max(0, 2 * u - 1)
        c.setFillColor(gray: 0, alpha: 1)
        for strona: CGFloat in [-1, 1] {
            let oko = oko(strona), x = pole.width / 2 + 5.5 * strona
            func odPowieki(do y: CGFloat) -> CGPath {
                let p = CGMutablePath()
                p.move(to: CGPoint(x: x - 6, y: brzeg))
                p.addQuadCurve(to: CGPoint(x: x + 6, y: brzeg), control: CGPoint(x: x, y: 2 * srodek - brzeg))
                p.addLine(to: CGPoint(x: x + 6, y: y))
                p.addLine(to: CGPoint(x: x - 6, y: y))
                p.closeSubpath()
                return p
            }
            c.saveGState()
            c.addPath(odPowieki(do: pole.height)); c.clip()
            c.addPath(oko)
            if u < 1 { c.addEllipse(in: CGRect(x: pole.width / 2 + 5 * strona - 2.5, y: gora + 3, width: 5, height: 5)) }
            c.fillPath(using: .evenOdd)
            c.restoreGState()
            guard u > 0 else { continue }
            // Skóra powieki ledwo widoczna: zamknięte oko dalej ma swój kształt i nie jest tylko kreską.
            c.saveGState()
            c.addPath(odPowieki(do: 0)); c.clip()
            c.addPath(oko); c.setAlpha(0.16 * min(1, 2 * u)); c.fillPath()
            c.restoreGState()
        }
        c.move(to: CGPoint(x: pole.width / 2 - 1.7, y: gora + 9.3))
        c.addQuadCurve(to: CGPoint(x: pole.width / 2 + 1.7, y: gora + 9.3), control: CGPoint(x: pole.width / 2, y: gora + 8.5))
        c.addLine(to: CGPoint(x: pole.width / 2, y: gora + 12))
        c.closePath(); c.fillPath()
    }

    // Powieka rusza i zatrzymuje się miękko.
    static func wDrodze(od a: CGFloat, do b: CGFloat, _ u: CGFloat) -> CGFloat { a + (b - a) * u * u * (3 - 2 * u) }

    // Szablon: kolor dobiera sam pasek, jasny, ciemny albo podświetlony przy otwartym menu.
    static func obraz(powieka: CGFloat) -> NSImage {
        let i = NSImage(size: pole, flipped: true) { _ in
            guard let c = NSGraphicsContext.current?.cgContext else { return false }
            narysuj(w: c, powieka: powieka)
            return true
        }
        i.isTemplate = true
        return i
    }
}
