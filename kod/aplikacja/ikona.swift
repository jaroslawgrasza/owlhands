// Ikona Sowa.app: te same oczy, które patrzą z notcha, na jego czerni. Użycie: ikona katalog.iconset
import AppKit

func oczy(w c: CGContext) { // rysunek z Oczy w wyspa.swift
    for strona: CGFloat in [-1, 1] {
        c.saveGState()
        c.translateBy(x: 6.35 * strona, y: 0)
        c.scaleBy(x: strona, y: 1)
        c.move(to: CGPoint(x: -5.7, y: -2.7))
        c.addCurve(to: CGPoint(x: 5.65, y: -5.7), control1: CGPoint(x: -2.6, y: -5.2), control2: CGPoint(x: 2, y: -5.7))
        c.addCurve(to: CGPoint(x: 0, y: 5.8), control1: CGPoint(x: 6.6, y: 1.2), control2: CGPoint(x: 4.65, y: 5.8))
        c.addCurve(to: CGPoint(x: -5.7, y: -2.7), control1: CGPoint(x: -4.1, y: 5.8), control2: CGPoint(x: -6.2, y: 2.5))
        c.closePath()
        c.setFillColor(red: 1, green: 0.976, blue: 0.91, alpha: 1); c.fillPath()
        c.setFillColor(gray: 0.02, alpha: 1); c.fillEllipse(in: CGRect(x: -3.45, y: -2.65, width: 5.9, height: 5.9))
        c.setFillColor(gray: 1, alpha: 1); c.fillEllipse(in: CGRect(x: -0.5 - strona - 0.7, y: -1.7, width: 1.4, height: 1.4))
        c.restoreGState()
    }
    c.move(to: CGPoint(x: -1.95, y: 4.2))
    c.addQuadCurve(to: CGPoint(x: 1.95, y: 4.2), control: CGPoint(x: 0, y: 2.5))
    c.addLine(to: CGPoint(x: 0, y: 7.7))
    c.closePath()
    c.setFillColor(red: 1, green: 0.73, blue: 0.31, alpha: 1); c.fillPath()
}

let katalog = URL(fileURLWithPath: CommandLine.arguments[1])
try FileManager.default.createDirectory(at: katalog, withIntermediateDirectories: true)
for bok in [16, 32, 128, 256, 512] { for skala in [1, 2] {
    let n = bok * skala, s = CGFloat(n) / 1024
    let c = CGContext(data: nil, width: n, height: n, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    c.translateBy(x: 0, y: CGFloat(n)); c.scaleBy(x: s, y: -s)
    c.addPath(CGPath(roundedRect: CGRect(x: 100, y: 100, width: 824, height: 824), cornerWidth: 185, cornerHeight: 185, transform: nil))
    c.setFillColor(gray: 0.015, alpha: 1); c.fillPath()
    c.translateBy(x: 512, y: 500); c.scaleBy(x: 25, y: 25)
    oczy(w: c)
    let nazwa = "icon_\(bok)x\(bok)\(skala == 2 ? "@2x" : "").png"
    try NSBitmapImageRep(cgImage: c.makeImage()!).representation(using: .png, properties: [:])!.write(to: katalog.appendingPathComponent(nazwa))
} }
