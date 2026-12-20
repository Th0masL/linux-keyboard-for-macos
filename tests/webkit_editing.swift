// Exercise the macOS shortcuts produced by the browser rules in a local WebKit page.
import AppKit
import WebKit

let app = NSApplication.shared
let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 600, height: 200),
                      styleMask: [.titled], backing: .buffered, defer: false)
let web = WKWebView(frame: window.contentView!.bounds)
window.contentView = web
window.makeFirstResponder(web)
// The middle visual line is "alpha beta" in each fixture. A soft wrap
// includes the trailing space for End but excludes it for word movement.
typealias Check = (name: String, code: UInt16, shift: Bool, option: Bool, expected: String)

func cases(wrapped: Bool) -> [Check] {
    let start = wrapped ? 16 : 4
    let pos = start + 5
    let word = start + 10
    let end = wrapped ? word + 1 : word
    let paragraph = wrapped ? 37 : 14
    let moves: [(String, UInt16, Int, Bool)] = [
        ("Home", 123, start, false), ("End", 124, end, false),
        ("Ctrl+Home", 126, 0, false), ("Ctrl+End", 125, paragraph + 4, false),
        ("Word left", 123, start, true), ("Word right", 124, word, true),
        ("Paragraph up", 126, 4, true), ("Paragraph down", 125, paragraph, true)
    ]
    var checks: [Check] = []
    for (name, code, edge, option) in moves {
        checks.append((name, code, false, option, "\(edge),\(edge)"))
        checks.append((name + " with Shift", code, true, option, "\(min(pos, edge)),\(max(pos, edge))"))
    }
    checks.append(("Word delete backward", 51, false, true, "\(start),\(start)"))
    checks.append(("Word delete forward", 117, false, true, "\(pos),\(pos)"))
    return checks
}

func evaluate(_ script: String) -> String {
    var result: String?
    web.evaluateJavaScript(script) { value, error in
        if let error = error { print(error); exit(1) }
        result = value as? String ?? ""
    }
    while result == nil { RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.01)) }
    return result!
}

web.loadHTMLString("""
    <style>
    textarea, div { font:16px monospace; white-space:pre-wrap; height:7em; overflow:hidden; box-sizing:content-box }
    </style>
    <textarea id="plain"></textarea><div id="rich" contenteditable="true"></div>
    <script>
    function reset(rich, wrapped) {
        const field = document.getElementById(rich ? 'rich' : 'plain');
        field.style.width = wrapped ? '12.5ch' : '40ch';
        const before = wrapped ? 'top\\nfirst words ' : 'top\\n';
        const after = wrapped ? ' last words\\nend' : '\\nend';
        if (rich) {
            field.innerHTML = before + '<b>alpha</b> <i>beta</i>' + after;
            field.focus();
            getSelection().collapse(field.querySelector('b').firstChild, 5);
        } else {
            field.value = before + 'alpha beta' + after;
            field.focus();
            field.setSelectionRange(before.length + 5, before.length + 5);
        }
    }
    function formattingIntact() {
        const field = document.getElementById('rich');
        return ['b', 'i'].every((tag, index) => {
            const word = index ? 'beta' : 'alpha';
            return !field.textContent.includes(word) || field.querySelector(tag)?.textContent === word;
        });
    }
    function selection() {
        const field = document.activeElement;
        if (field.id === 'plain') return [field.selectionStart, field.selectionEnd].join(',');
        const range = getSelection().getRangeAt(0);
        const prefix = document.createRange();
        prefix.selectNodeContents(field);
        prefix.setEnd(range.startContainer, range.startOffset);
        const start = prefix.toString().length;
        return [start, start + range.toString().length].join(',');
    }
    </script>
    """, baseURL: nil)
while web.isLoading { RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.01)) }
var failures = 0

func exercise(rich: Bool, wrapped: Bool) {
    let context = (rich ? "rich" : "plain") + (wrapped ? " wrapped" : "")
    for (name, code, shift, option, expected) in cases(wrapped: wrapped) {
        _ = evaluate("reset(\(rich), \(wrapped))")
        let key = [51:"\u{7f}", 117:"\u{f728}", 123:"\u{f702}", 124:"\u{f703}", 125:"\u{f701}", 126:"\u{f700}"][Int(code)]!
        var flags: NSEvent.ModifierFlags = [option ? .option : .command, .function, .numericPad]
        if code == 51 { flags = [.option] }
        if code == 117 { flags = [.option, .function] }
        if shift { flags.insert(.shift) }
        let event = NSEvent.keyEvent(with: .keyDown, location: .zero, modifierFlags: flags,
                                     timestamp: 0, windowNumber: window.windowNumber, context: nil,
                                     characters: key, charactersIgnoringModifiers: key,
                                     isARepeat: false, keyCode: code)!
        web.keyDown(with: event)
        let actual = evaluate("selection()")
        let line = code == 51 ? " beta" : (code == 117 ? "alpha" : "alpha beta")
        let value = evaluate(rich ? "rich.innerText.replace(/\\u00a0/g, ' ')" : "plain.value")
        let middle = wrapped ? "first words \(line) last words" : line
        let intact = !rich || evaluate("String(formattingIntact())") == "true"
        if !intact || actual != expected || value != "top\n\(middle)\nend" {
            failures += 1
            print("FAIL \(context) \(name) expected \(expected), received \(actual), text \(value.debugDescription), formatting intact \(intact)")
        } else {
            print("PASS \(context) \(name)")
        }
    }
}

for rich in [false, true] {
    exercise(rich: rich, wrapped: false)
    exercise(rich: rich, wrapped: true)
}
exit(failures == 0 ? 0 : 1)
