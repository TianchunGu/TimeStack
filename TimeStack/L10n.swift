import Foundation

/// Resolve every UI title through the same bundle, including dynamic button
/// labels, interpolated units, AppKit dialogs and accessibility help.
enum L10n {
    static func text(_ key: String) -> String {
        NSLocalizedString(key, comment: "")
    }

    static func format(_ key: String, _ value: CVarArg) -> String {
        String(format: text(key), locale: Locale.current, value)
    }
}
