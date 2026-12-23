import AppKit
// Lacet's icon: a cream road on a fir-green tile, doubling back twice like a mountain road's hairpin bends.
let size: CGFloat = 1024

func color(_ hex: UInt32) -> NSColor {
    NSColor(srgbRed: CGFloat((hex >> 16) & 0xFF) / 255, green: CGFloat((hex >> 8) & 0xFF) / 255, blue: CGFloat(hex & 0xFF) / 255, alpha: 1)
}

/// Apple's continuous-corner tile is a superellipse, not a rounded rectangle.
func squircle(_ rect: NSRect, exponent n: CGFloat = 5) -> NSBezierPath {
    let path = NSBezierPath()
    let a = rect.width / 2, b = rect.height / 2
    for i in 0...720 {
        let t = CGFloat(i) / 720 * 2 * .pi
        let c = cos(t), s = sin(t)
        let point = NSPoint(x: rect.midX + a * (c < 0 ? -1 : 1) * pow(abs(c), 2 / n),
                            y: rect.midY + b * (s < 0 ? -1 : 1) * pow(abs(s), 2 / n))
        i == 0 ? path.move(to: point) : path.line(to: point)
    }
    path.close()
    return path
}

let image = NSImage(size: NSSize(width: size, height: size), flipped: false) { _ in
    // The standard macOS icon grid: an 824pt tile centered on the 1024pt canvas.
    let tile = NSRect(x: 100, y: 100, width: 824, height: 824)
    color(0x1F4D3A).setFill()
    squircle(tile).fill()
    squircle(tile).addClip()

    // The road comes in from the left edge, turns back at the right, again at the left, and leaves by the right edge.
    let top: CGFloat = 700, bottom: CGFloat = 324, middle = (top + bottom) / 2, radius = (top - bottom) / 4
    let turnRight: CGFloat = 660, turnLeft: CGFloat = 364
    let ribbon = NSBezierPath()
    ribbon.move(to: NSPoint(x: 0, y: bottom))
    ribbon.line(to: NSPoint(x: turnRight, y: bottom))
    ribbon.appendArc(withCenter: NSPoint(x: turnRight, y: bottom + radius), radius: radius, startAngle: -90, endAngle: 90)
    ribbon.line(to: NSPoint(x: turnLeft, y: middle))
    ribbon.appendArc(withCenter: NSPoint(x: turnLeft, y: middle + radius), radius: radius, startAngle: 270, endAngle: 90, clockwise: true)
    ribbon.line(to: NSPoint(x: 1024, y: top))
    ribbon.lineWidth = 92
    ribbon.lineCapStyle = .round
    ribbon.lineJoinStyle = .round
    color(0xF1E9D2).setStroke()
    ribbon.stroke()
    return true
}

let out = CommandLine.arguments[1]
for px in [16, 32, 64, 128, 256, 512, 1024] {
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: px, pixelsHigh: px, bitsPerSample: 8, samplesPerPixel: 4,
                               hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSGraphicsContext.current?.imageInterpolation = .high
    image.draw(in: NSRect(x: 0, y: 0, width: px, height: px))
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "\(out)/icon_\(px).png"))
}
