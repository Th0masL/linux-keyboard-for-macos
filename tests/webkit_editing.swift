// Exercise the macOS shortcuts produced by the browser rules in a local WebKit page.
import AppKit
import WebKit

let app = NSApplication.shared
let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 600, height: 200),
                      styleMask: [.titled], backing: .buffered, defer: false)
let web = WKWebView(frame: window.contentView!.bounds)
window.contentView = web
window.makeFirstResponder(web)
let cases: [(String, UInt16, Bool, String)] = [
    ("Home", 123, false, "4,4"), ("End", 124, false, "14,14"),
    ("Shift+Home", 123, true, "4,9"), ("Shift+End", 124, true, "9,14"),
    ("Ctrl+Home", 126, false, "0,0"), ("Ctrl+End", 125, false, "18,18"),
    ("Ctrl+Shift+Home", 126, true, "0,9"), ("Ctrl+Shift+End", 125, true, "9,18"),
    ("Word left", 123, false, "4,4"), ("Word right", 124, false, "14,14"),
    ("Word select left", 123, true, "4,9"), ("Word select right", 124, true, "9,14"),
    ("Word delete backward", 51, false, "4,4"), ("Word delete forward", 117, false, "9,9"),
    ("Paragraph up", 126, false, "4,4"), ("Paragraph down", 125, false, "14,14"),
    ("Paragraph select up", 126, true, "4,9"), ("Paragraph select down", 125, true, "9,14")
]

func evaluate(_ script: String) -> String {
    var result: String?
    web.evaluateJavaScript(script) { value, error in
        if let error = error { print(error); exit(1) }
        result = value as? String ?? ""
    }
    while result == nil { RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.01)) }
    return result!
}

web.loadHTMLString("<textarea id='editor'>top\nalpha beta\nend</textarea>", baseURL: nil)
while web.isLoading { RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.01)) }
var failures = 0
for (name, code, shift, expected) in cases {
    _ = evaluate("editor.value = editor.defaultValue; editor.focus(); editor.setSelectionRange(9,9)")
    let key = [51:"\u{7f}", 117:"\u{f728}", 123:"\u{f702}", 124:"\u{f703}", 125:"\u{f701}", 126:"\u{f700}"][Int(code)]!
    var flags: NSEvent.ModifierFlags = [.command, .function, .numericPad]
    if name.hasPrefix("Paragraph") || name.hasPrefix("Word") {
        flags.remove(.command)
        flags.insert(.option)
    }
    if code == 51 { flags = [.option] }
    if code == 117 { flags = [.option, .function] }
    if shift { flags.insert(.shift) }
    let event = NSEvent.keyEvent(with: .keyDown, location: .zero, modifierFlags: flags,
                                 timestamp: 0, windowNumber: window.windowNumber, context: nil,
                                 characters: key, charactersIgnoringModifiers: key,
                                 isARepeat: false, keyCode: code)!
    web.keyDown(with: event)
    let actual = evaluate("[editor.selectionStart,editor.selectionEnd].join(',')")
    let line = code == 51 ? " beta" : (code == 117 ? "alpha" : "alpha beta")
    let value = evaluate("editor.value")
    if actual != expected || value != "top\n\(line)\nend" {
        failures += 1
        print("FAIL \(name) expected \(expected), received \(actual)")
    } else {
        print("PASS \(name)")
    }
}
exit(failures == 0 ? 0 : 1)
