// Exercise the macOS key binding interpreter and a real, offscreen text view.
import AppKit

let app = NSApplication.shared
let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 600, height: 200),
                      styleMask: [.titled], backing: .buffered, defer: false)
let view = NSTextView(frame: window.contentView!.bounds)
window.contentView = view
window.makeFirstResponder(view)
let original = "top\nalpha beta\nend"
let home = "\u{f729}", end = "\u{f72b}", forwardDelete = "\u{f728}"
let left = "\u{f702}", right = "\u{f703}"
var failures = 0

func check(_ name: String, _ key: String, _ code: UInt16,
           _ flags: NSEvent.ModifierFlags, _ start: Int, _ length: Int = 0,
           text: String = original, cursor: Int = 9) {
    view.string = original
    view.setSelectedRange(NSRange(location: cursor, length: 0))
    let event = NSEvent.keyEvent(with: .keyDown, location: .zero,
        modifierFlags: flags.union(.function), timestamp: 0,
        windowNumber: window.windowNumber, context: nil,
        characters: key, charactersIgnoringModifiers: key,
        isARepeat: false, keyCode: code)!
    view.interpretKeyEvents([event])
    let actual = view.selectedRange()
    if view.string != text || actual != NSRange(location: start, length: length) {
        print("FAIL \(name) received \(actual) in \(view.string.debugDescription)")
        failures += 1
    } else {
        print("PASS \(name)")
    }
}

check("Home", home, 115, [], 4)
check("End", end, 119, [], 14)
check("Shift+Home", home, 115, .shift, 4, 5)
check("Shift+End", end, 119, .shift, 9, 5)
check("Ctrl+Home", home, 115, .command, 0)
check("Ctrl+End", end, 119, .command, 18)
check("Ctrl+Shift+Home", home, 115, [.command, .shift], 0, 9)
check("Ctrl+Shift+End", end, 119, [.command, .shift], 9, 9)
check("Ctrl+Left", left, 123, .option, 4)
check("Ctrl+Right", right, 124, .option, 14)
check("Ctrl+Shift+Left", left, 123, [.option, .shift], 4, 5)
check("Ctrl+Shift+Right", right, 124, [.option, .shift], 9, 5)
check("Ctrl+Delete", forwardDelete, 117, .command, 9, text: "top\nalpha\nend")
check("Option+Forward Delete", forwardDelete, 117, .option, 9, text: "top\nalpha\nend")
let up = "\u{f700}", down = "\u{f701}"
check("Ctrl+Up", up, 126, .option, 4)
check("Ctrl+Down", down, 125, .option, 14)
check("Ctrl+Shift+Up", up, 126, [.option, .shift], 4, 5)
check("Ctrl+Shift+Down", down, 125, [.option, .shift], 9, 5)
// Make wrapping deterministic by measuring the actual line fragment.
view.font = NSFont.monospacedSystemFont(ofSize: 14, weight: .regular)
let container = view.textContainer!
container.widthTracksTextView = false
container.containerSize = NSSize(width: 68, height: 600)
let layout = view.layoutManager!
view.string = original
layout.ensureLayout(for: container)
var range = NSRange()
_ = layout.lineFragmentRect(forGlyphAt: layout.glyphIndexForCharacter(at: 12), effectiveRange: &range)
let line = layout.characterRange(forGlyphRange: range, actualGlyphRange: nil)
if line.location <= 4 || line.location > 12 {
    print("FAIL fixture did not wrap")
    failures += 1
} else {
    check("Wrapped End", end, 119, [], line.location, cursor: 7)
    check("Wrapped Shift+End", end, 119, .shift, 7, line.location - 7, cursor: 7)
    check("Wrapped Ctrl+Down", down, 125, .option, 14, cursor: 7)
    check("Wrapped Ctrl+Shift+Down", down, 125, [.option, .shift], 7, 7, cursor: 7)
    check("Wrapped Ctrl+Right", right, 124, .option, 14)
    check("Wrapped Ctrl+Shift+Right", right, 124, [.option, .shift], 9, 5)
    check("Wrapped Ctrl+Left", left, 123, .option, 4, cursor: 10)
    check("Wrapped Ctrl+Shift+Left", left, 123, [.option, .shift], 4, 6, cursor: 10)
    check("Wrapped Home", home, 115, [], line.location, cursor: 12)
    check("Wrapped Shift+Home", home, 115, .shift, line.location, 12 - line.location, cursor: 12)
    check("Wrapped Ctrl+Up", up, 126, .option, 4, cursor: 12)
    check("Wrapped Ctrl+Shift+Home", home, 115, [.command, .shift], 0, 12, cursor: 12)
}
exit(failures == 0 ? 0 : 1)
