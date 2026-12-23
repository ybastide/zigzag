import Foundation

/// What a built app says where upstream's words say Zigzag: scripts/rebrand.py renames the compiled translations,
/// so a test that reads upstream's catalog or keys expects this of them.
func ownName(_ upstream: String) -> String {
    let edge = "[A-Za-z0-9_]"
    var text = upstream
    for (old, new) in [("Zigzag", "Lacet"), ("ZIGZAG", "LACET")] {
        text = text.replacingOccurrences(of: "(?<!\(edge))\(old)(?!\(edge))", with: new, options: .regularExpression)
    }
    return text.replacingOccurrences(of: "(?<![-./:A-Za-z0-9_])zigzag(?![-/:A-Za-z0-9_]|\\.[A-Za-z])", with: "lacet", options: .regularExpression)
}
