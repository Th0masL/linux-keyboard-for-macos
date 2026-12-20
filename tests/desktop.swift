// Keys target a fixture PID except in the guarded dialogs test. Clicks use window-server hit testing.
// No global event tap, keyboard recording, clipboard reads or permission changes.
import AppKit
import ApplicationServices

let fm = FileManager.default
let id = "KeyboardCheck-" + String(UUID().uuidString.prefix(8))
let root = fm.temporaryDirectory.appendingPathComponent(id)
let report = fm.homeDirectoryForCurrentUser.appendingPathComponent("Library/Logs/LinuxKeyboardCheck.log")
var lines = [String]()
struct Failure: Error {}

func log(_ line: String) {
    lines.append(line)
    try? (lines.joined(separator: "\n") + "\n").write(to: report, atomically: true, encoding: .utf8)
}

func pauseFor(_ seconds: TimeInterval = 0.15) {
    RunLoop.current.run(until: Date(timeIntervalSinceNow: seconds))
}

func check(_ name: String, attempts: Int = 80, _ matches: () -> Bool) throws {
    for _ in 0..<attempts {
        if matches() { log("PASS " + name); return }
        pauseFor(0.1)
    }
    log("FAIL " + name)
    throw Failure()
}

func attr(_ element: AXUIElement, _ key: String) -> CFTypeRef? {
    var value: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, key as CFString, &value) == .success else { return nil }
    return value
}

struct Target {
    let pid: pid_t
    func title() -> String {
        guard NSWorkspace.shared.frontmostApplication?.processIdentifier == pid,
              let window = attr(AXUIElementCreateApplication(pid), "AXFocusedWindow") else { return "" }
        return attr(window as! AXUIElement, "AXTitle") as? String ?? ""
    }

    // Finder may move the rename field into an untitled window.
    func renameFocused() -> Bool {
        guard NSWorkspace.shared.frontmostApplication?.processIdentifier == pid,
              let focused = attr(AXUIElementCreateApplication(pid), "AXFocusedUIElement")
            else { return false }
        let element = focused as! AXUIElement
        return attr(element, "AXRole") as? String == "AXTextField"
            && (attr(element, "AXValue") as? String ?? "").hasPrefix(id + " ")
    }

    func key(_ expected: String, _ code: CGKeyCode, _ flags: CGEventFlags = .maskCommand,
             rename: Bool = false) throws {
        guard !expected.isEmpty, (rename ? renameFocused() : title().contains(expected)) else {
            log("STOP fixture lost focus")
            throw Failure()
        }
        for down in [true, false] {
            guard let event = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: down)
                else { throw Failure() }
            event.flags = flags
            event.postToPid(pid)
        }
        pauseFor()
    }
}

// Finder exposes URLs on images or on filename fields inside rows.
func finderItem(_ element: AXUIElement, matching path: String, depth: Int = 4) -> AXUIElement? {
    if let url = attr(element, "AXURL") as? URL, url.isFileURL,
       url.resolvingSymlinksInPath().path == path { return element }
    guard depth > 0 else { return nil }
    for child in attr(element, "AXChildren") as? [AXUIElement] ?? [] {
        if let item = finderItem(child, matching: path, depth: depth - 1) { return item }
    }
    return nil
}

func finderSelected(_ app: AXUIElement, _ files: [URL]) -> Bool {
    guard let focus = attr(app, "AXFocusedUIElement") else { return false }
    let view = focus as! AXUIElement
    guard let selected = (attr(view, "AXSelectedRows") ?? attr(view, "AXSelectedChildren"))
        as? [AXUIElement], selected.count == files.count else { return false }
    return files.allSatisfy { file in
        let path = file.resolvingSymlinksInPath().path
        return selected.contains { finderItem($0, matching: path) != nil }
    }
}

let finderModes: [(String, CGKeyCode)] = [("icon", 18), ("list", 19), ("column", 20), ("gallery", 21)]

// Run each view in its own folder so view preferences stay with the fixture.
func finderViews() throws {
    guard let finder = NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.finder").first
        else { throw Failure() }
    let f = Target(pid: finder.processIdentifier)
    let app = AXUIElementCreateApplication(f.pid)
    for (name, shortcut) in finderModes {
        let folder = root.appendingPathComponent(id + "-" + name)
        let original = folder.appendingPathComponent(id + " child")
        let child = folder.appendingPathComponent(id + " childx")
        try fm.createDirectory(at: original, withIntermediateDirectories: true)
        let marker = original.appendingPathComponent(id + "-inside.txt")
        try Data(id.utf8).write(to: marker)
        let title = folder.lastPathComponent
        NSWorkspace.shared.open(folder)
        try check(name + " scratch window") { f.title() == title }
        defer {
            if [title, original.lastPathComponent, child.lastPathComponent].contains(f.title()) { try? f.key(id, 13) }
        }
        try f.key(title, shortcut)
        pauseFor(0.6)
        func role() -> String {
            guard let item = attr(app, "AXFocusedUIElement") else { return "" }
            return attr(item as! AXUIElement, "AXRole") as? String ?? ""
        }
        let expected = name == "list" ? "AXOutline" : "AXList"
        // In column view selecting a folder immediately changes the title.
        let selected = name == "column" ? original.lastPathComponent : title
        let renamed = name == "column" ? child.lastPathComponent : title
        NSWorkspace.shared.activateFileViewerSelecting([original])
        pauseFor(0.65)
        try check(name + " file view and selection") {
            f.title() == selected && role() == expected && finderSelected(app, [original])
        }
        try f.key(selected, 36, [])
        func editing(_ name: String) -> Bool {
            guard f.renameFocused(), let item = attr(app, "AXFocusedUIElement") else { return false }
            return attr(item as! AXUIElement, "AXValue") as? String == name
        }
        try check(name + " F2 starts rename") { editing(original.lastPathComponent) }
        try f.key(id, 124, [.maskNumericPad, .maskSecondaryFn], rename: true)
        try f.key(id, 7, [], rename: true)
        try check(name + " edit name") { editing(child.lastPathComponent) }
        try f.key(id, 36, [], rename: true)
        try check(name + " Return commits rename") {
            f.title() == renamed && role() == expected && fm.fileExists(atPath: child.path)
                && !fm.fileExists(atPath: original.path)
        }
        try f.key(renamed, 31)
        if name == "column" {
            // Open leaves focus on the folder. Right enters its preview column.
            try check("column Enter keeps folder selected") {
                f.title() == renamed && finderSelected(app, [child])
            }
            try f.key(renamed, 124, [.maskNumericPad, .maskSecondaryFn])
            try check("column Right selects child item") {
                f.title() == renamed && finderSelected(app, [child.appendingPathComponent(marker.lastPathComponent)])
            }
        } else {
            try check(name + " Enter opens folder") { f.title() == child.lastPathComponent }
        }
        try f.key(child.lastPathComponent, 126, [.maskCommand, .maskNumericPad, .maskSecondaryFn])
        try check(name + " Alt+Up") { f.title() == title }
        try f.key(title, 33)
        try check(name + " Alt+Left") { f.title() == child.lastPathComponent }
        try f.key(child.lastPathComponent, 30)
        try check(name + " Alt+Right") { f.title() == title }
        guard let window = attr(app, "AXFocusedWindow") else { throw Failure() }
        func sheet() -> Bool {
            guard NSWorkspace.shared.frontmostApplication?.processIdentifier == f.pid,
                  let active = attr(app, "AXFocusedWindow") else { return false }
            let children = attr(window as! AXUIElement, "AXChildren") as? [AXUIElement] ?? []
            return children.contains { attr($0, "AXRole") as? String == "AXSheet" &&
                (CFEqual(active, window) || CFEqual(active, $0)) }
        }
        try f.key(title, 5, [.maskCommand, .maskShift])
        try check(name + " Ctrl+L opens Go to Folder") { sheet() }
        for down in [true, false] {
            guard sheet() || !down,
                  let event = CGEvent(keyboardEventSource: nil, virtualKey: 53, keyDown: down)
                else { throw Failure() }
            event.flags = []
            event.postToPid(f.pid)
        }
        try check(name + " Escape closes Go to Folder") { f.title() == title && !sheet() }
        try f.key(title, 45, [.maskCommand, .maskShift])
        try check(name + " Ctrl+Shift+N") {
            guard let files = try? fm.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil,
                                                         options: .skipsHiddenFiles) else { return false }
            return files.count == 2 && files.allSatisfy { $0.hasDirectoryPath }
        }
        if f.title() == title && role() == "AXTextField" { try f.key(title, 53, []) }
    }
}

func finder() throws {
    let child = id + "-child"
    let path = root.appendingPathComponent(child)
    try fm.createDirectory(at: path, withIntermediateDirectories: false)
    NSWorkspace.shared.activateFileViewerSelecting([path])
    guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.finder").first
        else { throw Failure() }
    let f = Target(pid: app.processIdentifier)
    try check("selected scratch item") { f.title() == id }
    try f.key(id, 31)
    try check("open selected folder") { f.title() == child }
    try f.key(child, 126, [.maskCommand, .maskNumericPad, .maskSecondaryFn])
    try check("parent folder") { f.title() == id }
    try f.key(id, 33)
    try check("back") { f.title() == child }
    try f.key(child, 30)
    try check("forward") { f.title() == id }
    try f.key(id, 13)
}

// Reset only the selection in a known scratch document or folder name.
// Check the current value again before every edit and after undo.
// Opt-in only. Supply HTML and RTF as well as a plain representation so
// a regular paste has to preserve styling before plain paste can pass.
let pasteToken = "FreshPaste"

func pasteFixture(_ target: Target, plain: Bool, matchStyle: Bool) throws {
    guard target.title().contains(id) else { throw Failure() }
    let source = NSAttributedString(string: pasteToken, attributes: [
        .font: NSFont.boldSystemFont(ofSize: 33), .foregroundColor: NSColor.red
    ])
    let data = try source.data(from: NSRange(location: 0, length: source.length),
                               documentAttributes: [.documentType: NSAttributedString.DocumentType.rtf])
    let html = "<b style='font-weight:700;color:red;font-size:33pt'>\(pasteToken)</b>"
    let item = NSPasteboardItem()
    guard item.setString(pasteToken, forType: .string), item.setData(data, forType: .rtf),
          item.setString(html, forType: .html) else { throw Failure() }
    let board = NSPasteboard.general
    board.clearContents()
    guard board.writeObjects([item]) else { throw Failure() }
    let generation = board.changeCount
    pauseFor(0.3)
    guard generation == board.changeCount else { throw Failure() }
    var flags: CGEventFlags = .maskCommand
    if plain {
        flags.insert(.maskShift)
        if matchStyle { flags.insert(.maskAlternate) }
    }
    try target.key(id, 9, flags)
}

func textEditPaste() throws {
    let doc = root.appendingPathComponent(id + ".rtf")
    let base = NSAttributedString(string: "Base", attributes: [.font: NSFont.systemFont(ofSize: 14)])
    try base.data(from: NSRange(location: 0, length: base.length),
                  documentAttributes: [.documentType: NSAttributedString.DocumentType.rtf]).write(to: doc)
    let p = Process()
    p.executableURL = URL(fileURLWithPath: "/usr/bin/open")
    p.arguments = ["-b", "com.apple.TextEdit", doc.path]
    try p.run()
    p.waitUntilExit()
    guard p.terminationStatus == 0,
          let app = NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.TextEdit").first
        else { throw Failure() }
    let b = Target(pid: app.processIdentifier)
    try check("TextEdit scratch document") { b.title().contains(id) }
    try b.key(id, 124, [.maskCommand, .maskSecondaryFn, .maskNumericPad])
    for plain in [false, true] {
        try pasteFixture(b, plain: plain, matchStyle: true)
        try b.key(id, 1)
        try check(plain ? "TextEdit match style" : "TextEdit rich paste") {
            guard let text = try? NSAttributedString(url: doc, options: [:], documentAttributes: nil),
                  text.string == base.string + pasteToken,
                  let font = text.attribute(.font, at: base.length, effectiveRange: nil) as? NSFont,
                  let ref = text.attribute(.font, at: 0, effectiveRange: nil) as? NSFont else { return false }
            if plain {
                let color = text.attribute(.foregroundColor, at: base.length, effectiveRange: nil) as? NSColor
                return font == ref && color == text.attribute(.foregroundColor, at: 0, effectiveRange: nil) as? NSColor
            }
            return font.pointSize == 33 && NSFontManager.shared.traits(of: font).contains(.boldFontMask)
        }
        if !plain { try b.key(id, 6) }
    }
    try b.key(id, 13)
}

func nativeEditing(_ rename: Bool) throws {
    let prefix = "top\nalpha beta\n"
    let pair = "alpha beta"
    let paragraph = String(repeating: pair + " ", count: 100) + pair
    let text = rename ? id + " " + pair : prefix + paragraph + "\nend"
    let path = root.appendingPathComponent(rename ? text : id + ".txt")
    let bundle = rename ? "com.apple.finder" : "com.apple.TextEdit"
    if rename {
        try fm.createDirectory(at: path, withIntermediateDirectories: false)
        NSWorkspace.shared.activateFileViewerSelecting([path])
    } else {
        try text.write(to: path, atomically: true, encoding: .utf8)
        let open = Process()
        open.executableURL = URL(fileURLWithPath: "/usr/bin/open")
        open.arguments = ["-b", bundle, path.path]
        try open.run()
        open.waitUntilExit()
        guard open.terminationStatus == 0 else { throw Failure() }
    }
    guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: bundle).first
        else { throw Failure() }
    let target = Target(pid: app.processIdentifier)
    try check("scratch window", attempts: 150) { target.title().contains(id) }
    if rename {
        // List view avoids wrapping the unique folder name in an icon label.
        try target.key(id, 19)
        pauseFor(0.7)
        try target.key(id, 36, [])
    }
    func field(_ expected: String) -> AXUIElement? {
        guard (rename ? target.renameFocused() : target.title().contains(id)),
              let focused = attr(AXUIElementCreateApplication(target.pid), "AXFocusedUIElement")
            else { return nil }
        let element = focused as! AXUIElement
        guard attr(element, "AXValue") as? String == expected else { return nil }
        return element
    }
    func matches(_ from: Int, _ to: Int) -> Bool {
        guard let element = field(text), let selected = attr(element, "AXSelectedTextRange")
            else { return false }
        var range = CFRange()
        return AXValueGetValue(selected as! AXValue, .cfRange, &range)
            && range.location == min(from, to) && range.length == abs(from - to)
    }
    let start = rename ? id.count + 1 : 4
    let pos = start + 5
    let end = start + 10
    func reset(_ cursor: Int = pos) throws {
        guard let element = field(text) else { throw Failure() }
        var range = CFRange(location: cursor, length: 0)
        guard let value = AXValueCreate(.cfRange, &range),
              AXUIElementSetAttributeValue(element, "AXSelectedTextRange" as CFString, value) == .success
            else { throw Failure() }
        try check("reset") { matches(cursor, cursor) }
    }
    try check("scratch field") { field(text) != nil }
    let arrow: CGEventFlags = [.maskSecondaryFn, .maskNumericPad]
    var moves: [(CGKeyCode, String, Int, CGEventFlags)] = [
        (115, "Home", rename ? 0 : start, arrow), (119, "End", end, arrow),
        (123, "Ctrl+Left", start, arrow.union(.maskAlternate)),
        (124, "Ctrl+Right", end, arrow.union(.maskAlternate))
    ]
    if !rename {
        moves += [(115, "Ctrl+Home", 0, arrow.union(.maskCommand)),
                  (119, "Ctrl+End", text.count, arrow.union(.maskCommand)),
                  (126, "Ctrl+Up", start, arrow.union(.maskAlternate)),
                  (125, "Ctrl+Down", end, arrow.union(.maskAlternate))]
    }
    for (code, label, edge, flags) in moves {
        for shift in [false, true] {
            try reset()
            try target.key(id, code, shift ? flags.union(.maskShift) : flags, rename: rename)
            try check((shift ? "Shift+" : "") + label) { matches(shift ? pos : edge, edge) }
        }
    }
    for backward in [true, false] {
        try reset()
        try target.key(id, backward ? 51 : 117, backward ? .maskAlternate : [.maskAlternate, .maskSecondaryFn], rename: rename)
        let expected = text.replacingOccurrences(of: "alpha beta", with: backward ? " beta" : "alpha",
            options: .anchored, range: text.index(text.startIndex, offsetBy: start)..<text.endIndex)
        try check(backward ? "Ctrl+Backspace" : "Ctrl+Delete") { field(expected) != nil }
        try target.key(id, 6, rename: rename)
        try check("undo") { field(text) != nil }
    }
    if !rename {
        // Ask TextEdit where it actually wrapped this paragraph at the current width.
        guard let element = field(text) else { throw Failure() }
        var result: CFTypeRef?
        guard AXUIElementCopyParameterizedAttributeValue(element, "AXRangeForLine" as CFString,
                3 as NSNumber, &result) == .success, let value = result else { throw Failure() }
        let start = prefix.count
        let end = start + paragraph.count
        var line = CFRange()
        guard AXValueGetValue(value as! AXValue, .cfRange, &line),
              line.location > start, line.location + line.length < end else { log("FAIL no interior wrapped line"); throw Failure() }
        let left = line.location
        let right = left + line.length
        // Use the first complete word pair on this visual line.
        guard let word = stride(from: start, to: end, by: pair.count + 1)
            .first(where: { $0 >= left && $0 + pair.count <= right }) else { throw Failure() }
        let cursor = word + "alpha".count
        let wrapped: [(CGKeyCode, String, Int, CGEventFlags)] = [
            (115, "Home", left, arrow), (119, "End", right, arrow),
            (123, "Ctrl+Left", word, arrow.union(.maskAlternate)),
            (124, "Ctrl+Right", word + pair.count, arrow.union(.maskAlternate)),
            (126, "Ctrl+Up", start, arrow.union(.maskAlternate)),
            (125, "Ctrl+Down", end, arrow.union(.maskAlternate))
        ]
        for (code, label, edge, flags) in wrapped {
            for shift in [false, true] {
                try reset(cursor)
                try target.key(id, code, shift ? flags.union(.maskShift) : flags)
                try check("wrapped " + (shift ? "Shift+" : "") + label) {
                    matches(shift ? cursor : edge, edge)
                }
            }
        }
    }
    if rename {
        try target.key(id, 53, [], rename: true)
        try check("original folder name") { fm.fileExists(atPath: path.path) && field(text) == nil }
    }
    try target.key(id, 13)
}

// A fresh user-data directory keeps these child processes independent
// of any normal Chrome or editor session, even on a failed assertion.
func closeFixture(_ process: Process) {
    guard process.isRunning else { return }
    process.terminate()
    for _ in 0..<20 {
        if !process.isRunning { return }
        pauseFor(0.1)
    }
    if process.isRunning {
        kill(process.processIdentifier, SIGKILL)
        process.waitUntilExit()
    }
}

func chromiumName(_ mode: String) -> String {
    if mode.hasPrefix("brave") { return "Brave Browser" }
    return mode.hasPrefix("chrome-beta") ? "Google Chrome Beta" : "Google Chrome"
}

// Mouse checks require the target app and the fixture window to remain active.
func click(_ target: Target, _ expected: String, _ point: CGPoint, _ flags: CGEventFlags) throws {
    guard point.x.isFinite, point.y.isFinite else { throw Failure() }
    // macOS needs window-server hit testing for mouse events. Confirm the
    // topmost element at the point belongs to the disposable target.
    func ownsPoint() -> Bool {
        var hit: AXUIElement?
        var owner: pid_t = 0
        guard target.title().contains(expected),
              AXUIElementCopyElementAtPosition(AXUIElementCreateSystemWide(), Float(point.x),
                                               Float(point.y), &hit) == .success,
              let element = hit, AXUIElementGetPid(element, &owner) == .success else { return false }
        return owner == target.pid
    }
    for type in [CGEventType.mouseMoved, .leftMouseDown, .leftMouseUp] {
        guard type == .leftMouseUp || ownsPoint(),
              let event = CGEvent(mouseEventSource: nil, mouseType: type,
                                  mouseCursorPosition: point, mouseButton: .left) else { throw Failure() }
        event.flags = flags
        event.setIntegerValueField(.mouseEventClickState, value: 1)
        event.post(tap: .cgSessionEventTap)
        if type != .leftMouseDown { pauseFor(type == .mouseMoved ? 0.4 : 0.08) }
    }
}

func center(_ pos: CFTypeRef, _ size: CFTypeRef) throws -> CGPoint {
    var point = CGPoint.zero
    var bounds = CGSize.zero
    guard AXValueGetValue(pos as! AXValue, .cgPoint, &point),
          AXValueGetValue(size as! AXValue, .cgSize, &bounds),
          bounds.width > 0, bounds.height > 0 else { throw Failure() }
    return CGPoint(x: point.x + bounds.width/2, y: point.y + bounds.height/2)
}

func finderClicks() throws {
    guard let finder = NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.finder").first
        else { throw Failure() }
    let f = Target(pid: finder.processIdentifier)
    let app = AXUIElementCreateApplication(f.pid)
    for (name, shortcut) in finderModes {
        let folder = root.appendingPathComponent(id + "-" + name)
        try fm.createDirectory(at: folder, withIntermediateDirectories: false)
        let files = ["a.txt", "b.txt", "c.txt"].map { folder.appendingPathComponent($0) }
        for file in files { try Data(id.utf8).write(to: file) }
        let title = folder.lastPathComponent
        NSWorkspace.shared.activateFileViewerSelecting([files[0]])
        try check(name + " scratch window") { f.title() == title }
        defer { if f.title() == title { try? f.key(title, 13) } }
        try f.key(title, shortcut)
        pauseFor(0.7)
        try check(name + " initial selection") { f.title() == title && finderSelected(app, [files[0]]) }
        func select(_ flags: CGEventFlags, _ expected: [URL], _ label: String) throws {
            guard f.title() == title, let focus = attr(app, "AXFocusedUIElement"),
                  let item = finderItem(focus as! AXUIElement, matching: files[2].resolvingSymlinksInPath().path),
                  let pos = attr(item, "AXPosition"), let size = attr(item, "AXSize") else { throw Failure() }
            try click(f, title, try center(pos, size), flags)
            try check(name + " " + label) { f.title() == title && finderSelected(app, expected) }
        }
        let endpoints = [files[0], files[2]]
        try select(.maskCommand, endpoints, "Ctrl+click adds one item")
        try select(.maskCommand, [files[0]], "Ctrl+click removes one item")
        try select(.maskShift, name == "icon" ? endpoints : files,
                   name == "icon" ? "Shift+click adds one item" : "Shift+click selects a range")
    }
}

func editorClicks(_ target: Target, _ original: String, _ save: (String, String) throws -> Void) throws {
    // With screen reader support the accessible input follows the active
    // line and spans the longest line. The reference on line two is longer
    // than half the declaration, so the center falls inside the symbol.
    try target.key(id, 119, [.maskCommand, .maskSecondaryFn, .maskNumericPad])
    pauseFor(1)
    guard let focused = attr(AXUIElementCreateApplication(target.pid), "AXFocusedUIElement")
        else { throw Failure() }
    let field = focused as! AXUIElement
    guard let value = attr(field, "AXValue") as? String, value.hasSuffix("exampleReferenceToAlpha"),
          let pos = attr(field, "AXPosition"), let size = attr(field, "AXSize") else {
        log("STOP editor did not expose the reference line")
        throw Failure()
    }
    pauseFor(1)
    try click(target, id, try center(pos, size), .maskCommand)
    pauseFor(1)
    try target.key(id, 115, [.maskSecondaryFn, .maskNumericPad])
    try target.key(id, 7, [])
    try save("Ctrl+click definition", "x" + original)
}

func browserClicks(_ b: Target) throws {
    let app = AXUIElementCreateApplication(b.pid)
    func link(_ element: AXUIElement, depth: Int) -> AXUIElement? {
        guard depth > 0 else { return nil }
        if attr(element, "AXRole") as? String == "AXLink",
           (attr(element, "AXURL") as? URL)?.lastPathComponent == "clicked.html" { return element }
        for child in attr(element, "AXChildren") as? [AXUIElement] ?? [] {
            if let found = link(child, depth: depth - 1) { return found }
        }
        return nil
    }
    for flags: CGEventFlags in [.maskCommand, [.maskCommand, .maskShift], .maskShift] {
        guard b.title().contains(id + "-1!"),
              let win = attr(app, "AXFocusedWindow"),
              let item = link(win as! AXUIElement, depth: 20),
              let pos = attr(item, "AXPosition"), let size = attr(item, "AXSize") else {
            log("STOP missing fixture link")
            throw Failure()
        }
        try click(b, id + "-1!", try center(pos, size), flags)
        pauseFor(0.7)
        if flags == .maskCommand {
            try check("Ctrl+click keeps the original tab active") { b.title().contains(id + "-1!") }
            try b.key(id, 19)
        }
        let label = flags == .maskShift ? "Shift+click window" :
            (flags == .maskCommand ? "Ctrl+click background tab" : "Ctrl+Shift+click foreground tab")
        try check(label) {
            b.title().contains(id + "-clicked") &&
                (attr(app, "AXWindows") as? [AXUIElement])?.count == (flags == .maskShift ? 2 : 1)
        }
        try b.key(id, 13)
        try check("return to original tab") { b.title().contains(id + "-1!") }
        pauseFor(0.4)
    }
}

func addressBar(_ b: Target, page: String) throws {
    let app = AXUIElementCreateApplication(b.pid)
    func field() -> AXUIElement? {
        guard b.title().contains(id), let item = attr(app, "AXFocusedUIElement") else { return nil }
        let element = item as! AXUIElement
        let role = attr(element, "AXRole") as? String
        return role == "AXTextField" || role == "AXComboBox" ? element : nil
    }
    func query(_ value: String, _ start: Int, _ length: Int = 0) -> Bool {
        guard let item = field(), attr(item, "AXValue") as? String == value,
              let selected = attr(item, "AXSelectedTextRange") else { return false }
        var range = CFRange()
        return AXValueGetValue(selected as! AXValue, .cfRange, &range)
            && range.location == start && range.length == length
    }
    try b.key(id, 37)
    try check("Ctrl+L address field") {
        guard let item = field() else { return false }
        return (attr(item, "AXValue") as? String ?? "").contains(page)
    }
    // Never submit the query. A space separates words without URL punctuation.
    for code: CGKeyCode in [0, 11, 49, 8, 2] { try b.key(id, code, []) }
    let text = "ab cd"
    try check("address text") { query(text, 5) }
    let arrow: CGEventFlags = [.maskNumericPad, .maskSecondaryFn]
    let line = arrow.union(.maskCommand)
    let word = arrow.union(.maskAlternate)
    try b.key(id, 123, line)
    try check("address Home") { query(text, 0) }
    try b.key(id, 124, line)
    try check("address End") { query(text, 5) }
    try b.key(id, 123, word)
    try check("address Ctrl+Left") { query(text, 3) }
    try b.key(id, 124, word.union(.maskShift))
    try check("address Ctrl+Shift+Right") { query(text, 3, 2) }
    try b.key(id, 123, line)
    try b.key(id, 124, word)
    try check("address Ctrl+Right") { query(text, 2) }
    try b.key(id, 123, word.union(.maskShift))
    try check("address Ctrl+Shift+Left") { query(text, 0, 2) }
    try b.key(id, 124, line)
    try b.key(id, 51, .maskAlternate)
    try check("address Ctrl+Backspace") { query("ab ", 3) }
    try b.key(id, 123, line)
    try b.key(id, 117, [.maskAlternate, .maskSecondaryFn])
    try check("address Ctrl+Delete") { query(" ", 0) }
    try b.key(id, 53, [])
}

func chromium(_ mode: String) throws {
    let p = Process()
    let profile = root.appendingPathComponent("profile")
    var pages = [String]()
    let clicks = mode.hasSuffix("-clicks")
    if clicks {
        let start = root.appendingPathComponent("start.html")
        let next = root.appendingPathComponent("clicked.html")
        try "<title>\(id)-1!</title><a style='font-size:35px' href='clicked.html'>\(id)</a>"
            .write(to: start, atomically: true, encoding: .utf8)
        try "<title>\(id)-clicked</title>".write(to: next, atomically: true, encoding: .utf8)
        pages.append(start.absoluteString)
    }
    for i in 1...10 where !clicks {
        let page = root.appendingPathComponent("tab\(i).html")
        let html = """
            <!doctype html><title>\(id)-\(i)</title>
            <script>
            const reload = performance.getEntriesByType('navigation')[0]?.type === 'reload';
            const initial = innerWidth;
            function update() {
              document.title = '\(id)-\(i)' + location.hash + (reload ? '-reload' : '') + (innerWidth < initial-30 ? '-zoom' : '');
            }
            onhashchange = onresize = update;
            update();
            addEventListener('keydown', e => { if (e.key == 'x') location.hash = 'page2'; });
            </script>
            """
        try html.write(to: page, atomically: true, encoding: .utf8)
        pages.append(page.absoluteString)
    }
    let name = chromiumName(mode)
    p.executableURL = URL(fileURLWithPath: "/Applications/\(name).app/Contents/MacOS/\(name)")
    p.arguments = ["--user-data-dir=" + profile.path, "--no-first-run", "--no-default-browser-check",
                   "--disable-sync", "--disable-background-networking", "--force-renderer-accessibility",
                   "--new-window"] + pages
    p.standardOutput = FileHandle.nullDevice
    p.standardError = FileHandle.nullDevice
    try p.run()
    defer { closeFixture(p) }
    let b = Target(pid: p.processIdentifier)
    try check("local fixtures", attempts: 300) { b.title().contains(id) }
    pauseFor(1)
    if clicks { return try browserClicks(b) }
    // A tenth tab distinguishes Cmd+9 (last) from the ninth position.
    let digits: [CGKeyCode] = [18, 19, 20, 21, 23, 22, 26, 28, 25]
    for (index, key) in digits.enumerated() {
        try b.key(id, key)
        let tab = index == 8 ? 10 : index + 1
        try check("Ctrl+\(index + 1) selects tab \(tab)") {
            b.title().hasPrefix(id + "-\(tab) ") || b.title() == id + "-\(tab)"
        }
    }
    for (key, flags, tab, label) in [
        (CGKeyCode(33), CGEventFlags([.maskCommand, .maskShift]), 9, "Ctrl+PageUp"),
        (30, [.maskCommand, .maskShift], 10, "Ctrl+PageDown"),
        (48, [.maskControl, .maskShift], 9, "Ctrl+Shift+Tab"),
        (48, .maskControl, 10, "Ctrl+Tab")
    ] {
        try b.key(id, key, flags)
        try check(label) { b.title().contains(id + "-\(tab)") }
    }
    try b.key(id, 17)
    try check("new tab") { b.title().hasPrefix("New Tab") }
    // This PID only owns the disposable profile.
    try b.key("New Tab", 13)
    try check("close new tab") { b.title().contains(id + "-10") }
    try b.key(id, 13)
    try check("close last page") { b.title().contains(id + "-9") }
    try b.key(id, 17, [.maskCommand, .maskShift])
    try check("reopen last page") { b.title().contains(id + "-10") }
    try b.key(id, 15)
    try check("reload") { b.title().contains(id + "-10-reload") }
    try b.key(id, 3)
    try check("find field") {
        guard let item = attr(AXUIElementCreateApplication(b.pid), "AXFocusedUIElement")
            else { return false }
        let field = item as! AXUIElement
        return attr(field, "AXRole") as? String == "AXTextField"
            && !(attr(field, "AXValue") as? String ?? "").contains("tab10.html")
    }
    try b.key(id, 53, [])
    try b.key(id, 18)
    try check("select first tab") { b.title().hasPrefix(id + "-1 ") || b.title() == id + "-1" }
    try b.key(id, 53, [])
    try b.key(id, 7, [])
    try check("navigate") { b.title().contains(id + "-1#page2") }
    try b.key(id, 33)
    try check("back") { b.title().contains(id + "-1") && !b.title().contains("#page2") }
    try b.key(id, 30)
    try check("forward") { b.title().contains(id + "-1#page2") }
    try b.key(id, 24)
    try check("zoom in") { b.title().contains("-zoom") }
    try b.key(id, 29)
    try check("reset zoom") { b.title().contains(id) && !b.title().contains("-zoom") }
    try addressBar(b, page: "tab1.html")
    try b.key(id, 19)
    let pageMods: CGEventFlags = [.maskControl, .maskShift, .maskSecondaryFn, .maskNumericPad]
    try b.key(id, 116, pageMods)
    try b.key(id, 18)
    try check("move tab left") { b.title().contains(id + "-2") }
    try b.key(id, 121, pageMods)
    try b.key(id, 18)
    try check("move tab right") { b.title().contains(id + "-1") }
    // Give the second window two tabs so closing a single tab cannot pass.
    try b.key(id, 45)
    try check("new browser window") { b.title().hasPrefix("New Tab") }
    try b.key("New Tab", 17)
    pauseFor(0.6)
    try b.key("New Tab", 13)
    try check("Ctrl+W keeps the second window") { b.title().hasPrefix("New Tab") }
    try b.key("New Tab", 17)
    pauseFor(0.6)
    try b.key("New Tab", 13, [.maskCommand, .maskShift])
    if mode == "brave" {
        // A fresh Brave profile can ask before closing a multi-tab window.
        // Confirm the exact prompt, then cancel. Never choose "Close all".
        func hasButton(_ item: AXUIElement, _ name: String, _ depth: Int = 10) -> Bool {
            guard depth > 0 else { return false }
            if attr(item, "AXRole") as? String == "AXButton",
               attr(item, "AXTitle") as? String == name { return true }
            return (attr(item, "AXChildren") as? [AXUIElement] ?? []).contains {
                hasButton($0, name, depth - 1)
            }
        }
        let app = AXUIElementCreateApplication(b.pid)
        func closePrompt() -> Bool {
            guard NSWorkspace.shared.frontmostApplication?.processIdentifier == b.pid,
                  let focused = attr(app, "AXFocusedWindow") else { return false }
            let sheet = focused as! AXUIElement
            return attr(sheet, "AXRole") as? String == "AXSheet"
                && hasButton(sheet, "Close all") && hasButton(sheet, "Cancel")
        }
        try check("Alt+F4 requests whole-window close") {
            b.title().contains(id + "-1#page2") || closePrompt()
        }
        if closePrompt() {
            // Modal sheets have an empty title. Target this isolated PID only.
            for down in [true, false] {
                guard let event = CGEvent(keyboardEventSource: nil, virtualKey: 53, keyDown: down)
                    else { throw Failure() }
                event.flags = []
                event.postToPid(b.pid)
            }
            try check("Brave close confirmation cancelled") { b.title().hasPrefix("New Tab") }
            try b.key("New Tab", 13)
            pauseFor(0.5)
            try b.key("New Tab", 13)
        }
    }
    try check("original window remains after close test") { b.title().contains(id + "-1#page2") }
    try b.key(id, 32, [.maskCommand, .maskAlternate])
    try check("source tab") { b.title().contains("tab1.html") }
    // Only the disposable Chromium profile may open these internal pages.
    try b.key("tab1.html", 18)
    try check("return from source") { b.title().contains(id + "-1#page2") }
    try b.key(id, 38, [.maskCommand, .maskShift])
    let downloads = ["Downloads", "Download History"]
    try check("downloads") { downloads.contains(where: b.title().hasPrefix) }
    guard let title = downloads.first(where: b.title().hasPrefix) else { throw Failure() }
    try b.key(title, 18)
    try check("return from downloads") { b.title().contains(id + "-1#page2") }
    try b.key(id, 16)
    try check("history") { b.title().hasPrefix("History") }
}

// Use only the two local fixture titles as targets in an existing browser.
func openBrowserPage(_ page: URL, safari: Bool) throws -> Target {
    let bundle = safari ? "com.apple.Safari" : "org.mozilla.firefox"
    let p = Process()
    p.executableURL = URL(fileURLWithPath: "/usr/bin/open")
    if let url = NSRunningApplication.runningApplications(withBundleIdentifier: bundle).first?.bundleURL {
        p.arguments = ["-a", url.path, page.path]
    } else {
        p.arguments = ["-b", bundle, page.path]
    }
    try p.run()
    p.waitUntilExit()
    guard p.terminationStatus == 0,
          let app = NSRunningApplication.runningApplications(withBundleIdentifier: bundle).first
        else { throw Failure() }
    return Target(pid: app.processIdentifier)
}

func browserTabs(safari: Bool) throws {
    func page(_ index: Int) throws -> URL {
        let url = root.appendingPathComponent("tab\(index).html")
        let html = """
            <!doctype html><meta charset="utf-8"><title>\(id)-\(index)!</title>
            <p>Keyboard check</p>
            <script>
            const initial = innerWidth;
            const reloaded = performance.getEntriesByType('navigation')[0]?.type === 'reload';
            function update() {
              document.title = '\(id)-\(index)!' + location.hash +
                (reloaded ? '-reload' : '') + (innerWidth < initial - 30 ? '-zoom' : '');
            }
            onhashchange = onresize = update;
            addEventListener('keydown', e => { if (e.key === 'x') location.hash = 'next'; });
            update();
            </script>
            """
        try html.write(to: url, atomically: true, encoding: .utf8)
        return url
    }
    let b = try openBrowserPage(page(1), safari: safari)
    defer {
        for _ in 0..<2 where b.title().contains(id) {
            try? b.key(id, 13)
            pauseFor(0.5)
        }
    }
    func tab(_ index: Int, _ label: String) throws {
        try check(label) { b.title().contains("\(id)-\(index)!") }
        pauseFor(0.5)
    }
    try tab(1, "first local tab")
    guard try openBrowserPage(page(2), safari: safari).pid == b.pid else { throw Failure() }
    try tab(2, "second local tab")
    let pageFlags: CGEventFlags = [.maskControl, .maskNumericPad, .maskSecondaryFn]
    let bracketFlags: CGEventFlags = [.maskCommand, .maskShift]
    try b.key(id, safari ? 33 : 116, safari ? bracketFlags : pageFlags)
    try tab(1, "Ctrl+PageUp")
    try b.key(id, safari ? 30 : 121, safari ? bracketFlags : pageFlags)
    try tab(2, "Ctrl+PageDown")
    try b.key(id, 48, [.maskControl, .maskShift])
    try tab(1, "Ctrl+Shift+Tab")
    try b.key(id, 48, .maskControl)
    try tab(2, "Ctrl+Tab")
    try b.key(id, 13)
    try tab(1, "close second tab")
    try b.key(id, 17, [.maskCommand, .maskShift])
    try tab(2, "reopen second tab")
    try b.key(id, 53, [])
    try b.key(id, 7, [])
    try check("navigate") { b.title().contains(id + "-2!#next") }
    try b.key(id, 33)
    try check("back") { b.title().contains(id + "-2!") && !b.title().contains("#next") }
    try b.key(id, 30)
    try check("forward") { b.title().contains(id + "-2!#next") }
    try b.key(id, 15)
    try check("reload") { b.title().contains(id + "-2!#next-reload") }
    try b.key(id, 24)
    try check("zoom in") { b.title().contains(id) && b.title().contains("-zoom") }
    try b.key(id, 29)
    try check("reset zoom") { b.title().contains(id) && !b.title().contains("-zoom") }
    try addressBar(b, page: "tab2.html")
}

// Measure actual selection offsets and page scroll, independently of
// the key events. A fresh local document keeps history checks isolated.
func browserEditing(_ mode: String, paste: Bool) throws {
    let profile = root.appendingPathComponent("profile")
    try fm.createDirectory(at: profile, withIntermediateDirectories: false)
    let page = root.appendingPathComponent("editing.html")
    let html = """
        <!doctype html><meta charset="utf-8"><title>\(id)-ready!</title>
        <style>body{height:500vh} textarea{display:block;width:40em;height:7em}
          .wrapped{font:16px monospace;width:12.5ch;box-sizing:content-box;overflow:hidden}
        </style>
        <input id="line" aria-label="\(id)" autofocus><textarea id="multi"></textarea>
        <div contenteditable="true" id="rich"></div>
        <div contenteditable="true" style="white-space:pre-wrap" id="compose"></div>
        <script>
        function report(state) {
          const title = '\(id)-' + state + '!';
          if (document.title !== title) document.title = title;
        }
        // Local chat fixture. No form, network request or real message.
        let chat = '';
        function observe() {
          const field = document.activeElement;
          if (chat && field.id === chat) {
            const text = chat === 'multi' ? field.value : field.innerText;
            if (text === 'one\\ntwo') return report(chat + '-newline');
            if (text !== 'onetwo') return report(chat + '-unexpected');
            return;
          }
          if (field.id === 'rich') {
            if (!field.textContent) return report('paste');
            if (field.textContent !== '\(pasteToken)') return report('unexpected');
            const base = getComputedStyle(field);
            const styles = [...field.querySelectorAll('*')].map(e => getComputedStyle(e));
            const rich = styles.some(s => Number(s.fontWeight) >= 600 && s.color === 'rgb(255, 0, 0)');
            const plain = styles.every(s => s.fontWeight === base.fontWeight &&
              s.color === base.color && s.fontSize === base.fontSize);
            return report(rich ? 'rich' : plain ? 'plain' : 'mixed');
          }
          if (field.matches('input,textarea,#compose')) {
            const multi = field.id !== 'line';
            const rich = field.id === 'compose';
            const wrapped = field.classList.contains('wrapped');
            const value = rich ? field.innerText.replace(/\\u00a0/g, ' ') : field.value;
            const before = wrapped ? 'top\\nfirst words ' : multi ? 'top\\n' : '';
            const after = wrapped ? ' last words\\nend' : multi ? '\\nend' : '';
            let edit = 'unexpected';
            if (value === before + 'alpha beta' + after) edit = 'original';
            if (value === before + ' beta' + after) edit = 'backward';
            if (value === before + 'alpha' + after) edit = 'forward';
            let start = field.selectionStart, end = field.selectionEnd;
            if (rich) {
              const sel = getSelection();
              if (!sel.rangeCount || !field.contains(sel.anchorNode)) return;
              const range = sel.getRangeAt(0);
              const prefix = document.createRange();
              prefix.selectNodeContents(field);
              prefix.setEnd(range.startContainer, range.startOffset);
              start = prefix.toString().length;
              end = start + range.toString().length;
            }
            report([field.id + (wrapped ? '-wrap' : ''), start, end, edit].join(':'));
          } else {
            const bottom = document.documentElement.scrollHeight - innerHeight;
            report(scrollY <= 1 ? 'top' : scrollY >= bottom - 1 ? 'bottom' : 'middle');
          }
        }
        addEventListener('keydown', e => {
          if (chat && e.target.id === chat && e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            if (e.ctrlKey || e.altKey) return report(chat + '-unexpected');
            return report(chat + (e.metaKey ? '-command' : '-enter'));
          }
          if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return;
          if (e.key === 'h' || e.key === 'i') {
            e.preventDefault();
            chat = e.key === 'h' ? 'multi' : 'compose';
            const box = document.getElementById(chat);
            box.focus();
            if (chat === 'multi') {
              box.value = 'onetwo';
              box.setSelectionRange(3, 3);
            } else {
              box.textContent = 'onetwo';
              getSelection().collapse(box.firstChild, 3);
            }
            return report(chat + '-ready');
          }
          chat = '';
          if (!['a','b','c','d','e','f','g'].includes(e.key)) return;
          e.preventDefault();
          const wrapped = e.key === 'f' || e.key === 'g';
          const before = wrapped ? 'top\\nfirst words ' : 'top\\n';
          const after = wrapped ? ' last words\\nend' : '\\nend';
          if (e.key === 'e' || e.key === 'g') {
            const box = document.getElementById('compose');
            box.classList.toggle('wrapped', wrapped);
            box.innerHTML = before + '<b>alpha</b> <i>beta</i>' + after;
            box.focus();
            getSelection().collapse(box.querySelector('b').firstChild, 5);
          } else if (e.key === 'd') {
            const box = document.getElementById('rich');
            box.textContent = '';
            box.focus();
          } else if (e.key === 'c') {
            document.activeElement.blur();
            scrollTo(0, innerHeight * 2);
          } else {
            const multi = e.key === 'b' || wrapped;
            const field = document.getElementById(multi ? 'multi' : 'line');
            field.classList.toggle('wrapped', wrapped);
            field.value = multi ? before + 'alpha beta' + after : 'alpha beta';
            field.focus();
            const pos = multi ? before.length + 5 : 5;
            field.setSelectionRange(pos, pos);
          }
          observe();
        });
        document.addEventListener('selectionchange', observe);
        document.addEventListener('input', observe);
        addEventListener('scroll', observe);
        addEventListener('keyup', observe);
        addEventListener('load', () => document.getElementById('line').focus());
        </script>
        """
    try html.write(to: page, atomically: true, encoding: .utf8)
    let p = Process()
    let safari = mode == "safari-editing"
    let firefox = mode == "firefox-editing"
    let existingBrowser = safari || firefox
    let name = existingBrowser ? (safari ? "Safari" : "Firefox") : chromiumName(mode)
    let browser: Target
    if existingBrowser {
        browser = try openBrowserPage(page, safari: safari)
    } else {
        p.executableURL = URL(fileURLWithPath: "/Applications/\(name).app/Contents/MacOS/\(name)")
        p.arguments = ["--user-data-dir=" + profile.path, "--no-first-run", "--no-default-browser-check",
                       "--disable-sync", "--disable-background-networking", "--new-window", page.absoluteString]
        p.standardOutput = FileHandle.nullDevice
        p.standardError = FileHandle.nullDevice
        try p.run()
        browser = Target(pid: p.processIdentifier)
    }
    defer {
        if existingBrowser {
            if browser.title().contains(id) { try? browser.key(id, 13) }
        } else {
            closeFixture(p)
        }
    }
    func expect(_ label: String, _ state: String) throws {
        do {
            try check(name + " " + label) { browser.title().contains(id + "-" + state + "!") }
        } catch {
            if let result = browser.title().components(separatedBy: id + "-").dropFirst().first?.split(separator: "!").first {
                log("Expected \(state), observed \(result)")
            }
            throw error
        }
    }
    try check(name + " local page", attempts: 200) { browser.title().contains(id + "-") }
    pauseFor(0.7)
    if safari {
        // A newly opened Safari tab may focus the address bar.
        func focusField(_ element: AXUIElement, _ depth: Int) -> Bool {
            if depth == 0 { return false }
            if attr(element, "AXRole") as? String == "AXTextField",
               attr(element, "AXDescription") as? String == id {
                return AXUIElementSetAttributeValue(element, "AXFocused" as CFString, kCFBooleanTrue) == .success
            }
            return (attr(element, "AXChildren") as? [AXUIElement] ?? []).contains { focusField($0, depth - 1) }
        }
        try check("Safari fixture field", attempts: 8) {
            guard browser.title().contains(id),
                  let window = attr(AXUIElementCreateApplication(browser.pid), "AXFocusedWindow") else { return false }
            return focusField(window as! AXUIElement, 18)
        }
    }
    if paste {
        for plain in [false, true] {
            try browser.key(id, 2, [])
            try expect("paste target", "paste")
            try pasteFixture(browser, plain: plain, matchStyle: safari)
            try expect(plain ? "plain paste" : "rich paste", plain ? "plain" : "rich")
        }
        return
    }
    func expectRole(_ role: String) throws {
        try check(name + " focus " + role) {
            guard let element = attr(AXUIElementCreateApplication(browser.pid), "AXFocusedUIElement")
                else { return false }
            return attr(element as! AXUIElement, "AXRole") as? String == role
        }
    }
    let command: CGEventFlags = [.maskCommand, .maskNumericPad, .maskSecondaryFn]
    for (field, trigger) in [("multi", CGKeyCode(4)), ("compose", CGKeyCode(34))] {
        try browser.key(id, trigger, [])
        try expect(field + " chat ready", field + "-ready")
        try browser.key(id, 36, [])
        try expect(field + " Enter", field + "-enter")
        try browser.key(id, 36)
        try expect(field + " Ctrl+Enter sends Command+Enter", field + "-command")
        try browser.key(id, 36, .maskShift)
        try expect(field + " Shift+Enter inserts newline", field + "-newline")
    }
    let fields: [(String, CGKeyCode)] = [("multi-wrap", 3), ("compose-wrap", 5), ("line", 0), ("multi", 11), ("compose", 14)]
    for (field, trigger) in fields {
        let multi = field != "line"
        let wrapped = field.hasSuffix("-wrap")
        let start = wrapped ? 16 : multi ? 4 : 0
        let pos = start + 5
        // The soft wrap follows the separator after "beta". End includes
        // that space, whereas the next word boundary precedes it.
        let wordEnd = start + 10
        let lineEnd = wordEnd + (wrapped ? 1 : 0)
        let paragraphEnd = wrapped ? wordEnd + " last words".count : wordEnd
        func reset() throws {
            try browser.key(id, trigger, [])
            try expect("reset", "\(field):\(pos):\(pos):original")
        }
        let option: CGEventFlags = [.maskAlternate, .maskNumericPad, .maskSecondaryFn]
        var moves: [(CGKeyCode, String, Int, CGEventFlags)] = [
            (123, "Home", start, command), (124, "End", lineEnd, command),
            (126, "Ctrl+Home", 0, command), (125, "Ctrl+End", multi ? paragraphEnd + 4 : 10, command),
            (123, "Ctrl+Left", start, option), (124, "Ctrl+Right", wordEnd, option)
        ]
        if multi {
            moves += [(126, "Ctrl+Up", 4, option), (125, "Ctrl+Down", paragraphEnd, option)]
        }
        for (key, label, edge, flags) in moves {
            for shift in [false, true] {
                try reset()
                if label == "Home" && !shift {
                    if field.hasPrefix("compose") {
                        // AXWebArea would select the page-scroll rule instead of line navigation.
                        try check(name + " rich text has editing focus") {
                            guard let focused = attr(AXUIElementCreateApplication(browser.pid), "AXFocusedUIElement"),
                                  let role = attr(focused as! AXUIElement, "AXRole") as? String else { return false }
                            return role != "AXWebArea"
                        }
                    } else {
                        try expectRole(multi ? "AXTextArea" : "AXTextField")
                    }
                }
                try browser.key(id, key, shift ? flags.union(.maskShift) : flags)
                let anchor = shift ? pos : edge
                try expect(field + (shift ? " Shift+" : " ") + label,
                           "\(field):\(min(anchor, edge)):\(max(anchor, edge)):original")
            }
        }
        try reset()
        try browser.key(id, 51, .maskAlternate)
        try expect(field + " Ctrl+Backspace", "\(field):\(start):\(start):backward")
        try reset()
        try browser.key(id, 117, [.maskAlternate, .maskSecondaryFn])
        try expect(field + " Ctrl+Delete", "\(field):\(pos):\(pos):forward")
    }
    try browser.key(id, 8, [])
    try expect("page focus", "middle")
    try expectRole("AXWebArea")
    if safari {
        try browser.key(id, 125, command)
        try expect("page End and Ctrl+End", "bottom")
        try browser.key(id, 126, command)
        try expect("page Home and Ctrl+Home", "top")
        return
    }
    let native: CGEventFlags = [.maskNumericPad, .maskSecondaryFn]
    try browser.key(id, 119, native)
    try expect("page End and Ctrl+End", "bottom")
    try browser.key(id, 115, native)
    try expect("page Home and Ctrl+Home", "top")
}

// ANSI C, A, B, D ... Z, with interrupt first.
let letters: [CGKeyCode] = [8, 0, 11, 2, 14, 3, 5, 4, 34, 38, 40, 37, 46,
                                45, 31, 35, 12, 15, 1, 17, 32, 9, 13, 7, 16, 6]

// Run only with scripts/check-terminal --desktop. The receiver changes
// its title after verifying each complete byte sequence in raw mode.
func terminal(_ token: String, linuxKeys: Bool) throws {
    let allowed = ["com.apple.Terminal", "com.googlecode.iterm2", "com.mitchellh.ghostty",
                   "com.github.wez.wezterm", "org.alacritty", "io.alacritty", "com.alacritty",
                   "net.kovidgoyal.kitty", "co.zeit.hyper", "com.raphaelamorim.rio"]
    try check("foreground terminal") {
        guard let app = NSWorkspace.shared.frontmostApplication,
              allowed.contains(app.bundleIdentifier ?? "") else { return false }
        return Target(pid: app.processIdentifier).title().contains("KeyboardCheck-" + token + "-01!")
    }
    guard let app = NSWorkspace.shared.frontmostApplication,
          allowed.contains(app.bundleIdentifier ?? "") else { throw Failure() }
    let target = Target(pid: app.processIdentifier)
    let ctrl = CGEventFlags.maskControl
    typealias Stroke = (CGKeyCode, CGEventFlags)
    var cases: [[Stroke]] = letters.map { [($0, ctrl)] }
    if app.bundleIdentifier == "com.mitchellh.ghostty" {
        cases[8] = [(48, [])]    // Ctrl+I -> Tab
        cases[12] = [(36, [])]   // Ctrl+M -> Return
    }
    let mark: CGEventFlags = app.bundleIdentifier == "com.github.wez.wezterm"
        ? .maskControl : [.maskControl, .maskShift]
    cases.append([(22, mark)])
    cases.append([(13, ctrl)])
    cases.append([(53, []), (33, []), (20, []), (50, .maskShift)])
    cases.append([(53, []), (2, [])])
    cases.append([(0, ctrl)])
    cases.append([(14, ctrl)])
    for code: CGKeyCode in [0, 11, 8, 2] {
        cases.append([(53, []), (33, []), (18, []), (41, []), (23, []), (code, .maskShift)])
    }
    cases.append([(53, []), (11, [])])
    cases.append([(53, []), (3, [])])
    if linuxKeys {
        cases = [
            [(53, []), (51, [])],
            [(53, []), (33, []), (20, []), (41, []), (23, []), (50, .maskShift)],
            [(53, []), (33, []), (18, []), (41, []), (23, []), (4, .maskShift)],
            [(53, []), (33, []), (18, []), (41, []), (23, []), (3, .maskShift)]
        ]
    }
    for (index, strokes) in cases.enumerated() {
        let marker = "KeyboardCheck-" + token + String(format: "-%02d!", index + 1)
        try check("receiver ready \(index + 1)") { target.title().contains(marker) }
        for (code, flags) in strokes { try target.key(marker, code, flags) }
    }
}

// Translate the bundled GNU nano fixture to US keyboard events. The two
// unmodified Home/End markers distinguish those keys from Ctrl+A and Ctrl+E.
func nanoKeys(_ target: Target, _ data: Data) throws {
    let arrow: CGEventFlags = [.maskSecondaryFn, .maskNumericPad]
    let special: [(String, CGKeyCode, CGEventFlags)] = [
        ("\u{1b}[H", 115, arrow), ("\u{1b}[F", 119, arrow),
        ("\u{1b}[1;5H", 115, arrow.union(.maskCommand)),
        ("\u{1b}[1;5F", 119, arrow.union(.maskCommand)),
        ("\u{1b}[1;5D", 123, arrow.union(.maskCommand)),
        ("\u{1b}[1;5C", 124, arrow.union(.maskCommand)),
        ("\u{1b}[3~", 117, .maskSecondaryFn),
        ("\u{1b}[3;5~", 117, [.maskCommand, .maskSecondaryFn]),
        ("\u{1b}\u{7f}", 51, .maskCommand),
        ("\u{1e}", 22, [.maskCommand, .maskShift]), ("\r", 36, []), (" ", 49, [])
    ]
    let alphabet = Array("cabdefghijklmnopqrstuvwxyz".utf8)
    var input = data[...]
    while let byte = input.first {
        if let (sequence, code, flags) = special.first(where: { input.starts(with: $0.0.utf8) }) {
            try target.key(id, code, flags)
            input = input.dropFirst(sequence.utf8.count)
        } else {
            let lower = byte < 27 ? byte + 96 : byte | 32
            guard let index = alphabet.firstIndex(of: lower) else { throw Failure() }
            let flags: CGEventFlags = byte < 27 ? .maskCommand : (byte < 97 ? .maskShift : [])
            try target.key(id, letters[index], flags)
            input = input.dropFirst()
        }
    }
}

// Check the effects of editor defaults on a disposable JavaScript file.
func dailyEditor(_ target: Target, _ file: URL, _ original: String,
                 _ save: (String, String) throws -> Void) throws {
    let arrow: CGEventFlags = [.maskSecondaryFn, .maskNumericPad]
    let cmdArrow = arrow.union(.maskCommand)
    let cmdShift: CGEventFlags = [.maskCommand, .maskShift]
    func key(_ code: CGKeyCode, _ flags: CGEventFlags = .maskCommand) throws {
        try target.key(id, code, flags)
    }
    func undo() throws {
        try key(6)
        try save("undo", original)
    }
    func top() throws { try key(115, cmdArrow) }
    try key(0)
    try key(7, [])
    try save("select all and save", "x")
    try undo()
    try key(6, cmdShift)
    try save("Ctrl+Shift+Z redo", "x")
    try undo()
    for modifier in [CGEventFlags.maskAlternate, .maskCommand] {
        let word = arrow.union(modifier)
        try top()
        try key(124, word.union(.maskShift))
        try key(7, [])
        try save("select next word", "x alpha = 1;\nconst beta = alpha;")
        try undo()
        try top()
        try key(117, modifier.union(.maskSecondaryFn))
        try save("delete next word", " alpha = 1;\nconst beta = alpha;")
        try undo()
        try top()
        try key(124, word)
        try key(51, modifier)
        try save("delete previous word", " alpha = 1;\nconst beta = alpha;")
        try undo()
    }
    try key(45)
    try check("new tab") { target.title().contains("Untitled") }
    try key(116, cmdArrow)
    try check("previous tab") { target.title().contains(file.lastPathComponent) }
    try key(121, cmdArrow)
    try check("next tab") { target.title().contains("Untitled") }
    // The MRU switcher completes only when the Control key goes up.
    for reverse in [false, true] {
        try key(48, reverse ? [.maskControl, .maskShift] : .maskControl)
        guard target.title().contains(id),
              let release = CGEvent(keyboardEventSource: nil, virtualKey: 59, keyDown: false)
            else { throw Failure() }
        release.type = .flagsChanged
        release.flags = []
        release.postToPid(target.pid)
        try check(reverse ? "Ctrl+Shift+Tab" : "Ctrl+Tab") {
            target.title().contains(reverse ? "Untitled" : file.lastPathComponent)
        }
    }
    try key(13)
    try check("close tab") { target.title().contains(file.lastPathComponent) }
    for replace in [false, true] {
        try top()
        try key(replace ? 4 : 3)
        func focused(_ label: String) -> Bool {
            guard let item = attr(AXUIElementCreateApplication(target.pid), "AXFocusedUIElement")
                else { return false }
            return attr(item as! AXUIElement, "AXDescription") as? String == label
        }
        try check("find field") { focused("Find") }
        try key(0)
        for code: CGKeyCode in [11, 14, 17, 0] { try key(code, []) }
        pauseFor(0.35)
        if !replace { try key(36, []) }
        if replace {
            try key(48, [])
            try check("replace field") { focused("Replace") }
            try key(7, [])
            try key(36, [])
        }
        try key(53, [])
        // Escape can dismiss the search history before the Find widget.
        pauseFor(0.35)
        if focused("Find") || focused("Replace") { try key(53, []) }
        if !replace { try key(7, []) }
        try save(replace ? "replace beta" : "find beta", "const alpha = 1;\nconst x = alpha;")
        try undo()
    }
    try top()
    try key(44)
    try save("Ctrl+/ comment", "// " + original)
    try undo()
    try top()
    try key(125, arrow.union(.maskAlternate))
    try save("Alt+Down", "const beta = alpha;\nconst alpha = 1;")
    try key(126, arrow.union(.maskAlternate))
    try save("Alt+Up", original)
    try top()
    try key(2)
    try key(2)
    try key(7, [])
    try save("Ctrl+D", "x alpha = 1;\nx beta = alpha;")
    try key(53, [])
    try undo()

    func usage() throws {
        try key(119, cmdArrow)
        try key(123, arrow)
        try key(123, arrow)
    }
    try usage()
    try key(111, .maskSecondaryFn)
    pauseFor(1)
    try key(115, arrow)
    try key(7, [])
    try save("F12 definition", "x" + original)
    try undo()
    try usage()
    try key(120, .maskSecondaryFn)
    pauseFor(0.9)
    try key(7, [])
    try key(36, [])
    pauseFor(0.6)
    try save("F2 rename", "const x = 1;\nconst beta = x;")
    try undo()

    try key(119, cmdArrow)
    try key(123, arrow)
    try key(51)
    for code: CGKeyCode in [0, 37, 35] { try key(code, []) }
    try save("completion prefix", "const alpha = 1;\nconst beta = alp;")
    try key(49, [.maskCommand, .maskAlternate, .maskShift])
    pauseFor(0.8)
    try key(48, [])
    try save("Ctrl+Space completion", original)
    for (label, code, flags) in [("Quick Open", CGKeyCode(35), CGEventFlags.maskCommand),
                                  ("Command Palette", 35, cmdShift), ("Search", 3, cmdShift)] {
        try key(code, flags)
        try check(label) {
            guard let focused = attr(AXUIElementCreateApplication(target.pid), "AXFocusedUIElement")
                else { return false }
            let item = focused as! AXUIElement
            let role = attr(item, "AXRole") as? String
            if label == "Search" {
                return role == "AXTextArea" && (attr(item, "AXDescription") as? String ?? "").contains("Search")
            }
            guard role == "AXMenuItem" || role == "AXStaticText",
                  let value = attr(item, "AXValue") as? String,
                  !value.isEmpty else { return false }
            return value.contains(file.lastPathComponent) == (label == "Quick Open")
        }
        try key(53, [])
    }
}

func editorFocus(_ target: Target, _ file: URL, _ original: String) throws {
    let cmdShift: CGEventFlags = [.maskCommand, .maskShift]
    let app = AXUIElementCreateApplication(target.pid)
    func focused(_ role: String, _ description: String, value: String? = nil) -> Bool {
        guard let item = attr(app, "AXFocusedUIElement") else { return false }
        let element = item as! AXUIElement
        return attr(element, "AXRole") as? String == role &&
            (attr(element, "AXDescription") as? String ?? "").hasPrefix(description) &&
            (value == nil || attr(element, "AXValue") as? String == value)
    }
    func key(_ code: CGKeyCode, _ flags: CGEventFlags = .maskCommand) throws {
        try target.key(id, code, flags)
    }
    func editor(_ label: String) throws {
        try check(label) { focused("AXTextArea", file.lastPathComponent, value: original) }
    }
    // Search, Settings, Find and the editor all report AXTextArea. Use
    // Option events here so editor commands cannot edit the file behind a query.
    let word: CGEventFlags = [.maskAlternate, .maskNumericPad, .maskSecondaryFn]
    func query(_ name: String) throws {
        try check(name + " focused") { focused("AXTextArea", name) }
        try key(0)
        for code: CGKeyCode in [0, 11, 49, 8, 2] { try key(code, []) }
        try check(name + " query") { focused("AXTextArea", name, value: "ab cd") }
        try key(51, .maskAlternate)
        try check(name + " Ctrl+Backspace") { focused("AXTextArea", name, value: "ab ") }
        try key(8, [])
        try key(2, [])
        try key(123, word)
        try key(124, word.union(.maskShift))
        try key(7, [])
        try check(name + " Ctrl+Left and Ctrl+Shift+Right") { focused("AXTextArea", name, value: "ab x") }
        try key(123, word)
        try key(117, [.maskAlternate, .maskSecondaryFn])
        try check(name + " Ctrl+Delete") { focused("AXTextArea", name, value: "ab ") }
        try key(0)
        try key(7, [])
        try check(name + " Ctrl+A") { focused("AXTextArea", name, value: "x") }
    }
    try key(43)
    try query("Search settings")
    try key(13)
    try editor("close Settings")
    try key(3)
    try query("Find")
    try key(53, [])
    try key(18)
    try check("leave Find") { focused("AXTextArea", file.lastPathComponent) }
    try key(1)
    try check("Find preserved file") { (try? String(contentsOf: file, encoding: .utf8)) == original }
    // The test shell acknowledges the first three control bytes in order.
    for (index, code) in [CGKeyCode(8), 0, 11].enumerated() {
        let round = "round \(index + 1)"
        try key(3, cmdShift)
        if index == 0 {
            try query("Search")
        } else {
            try check(round + " workspace search") { focused("AXTextArea", "Search") }
            try key(0)
            try key(7, [])
            try check(round + " search edit") { focused("AXTextArea", "Search", value: "x") }
        }
        try key(18)
        try editor(round + " Ctrl+1 from search")
        try key(50, .maskControl)
        try check(round + " terminal ready") {
            fm.fileExists(atPath: root.appendingPathComponent("ready-1").path)
                && focused("AXTextField", "Terminal")
        }
        try key(3, cmdShift)
        try check(round + " Ctrl+Shift+F terminal find") { focused("AXTextField", "Find") }
        try key(53, [])
        try check(round + " Escape returns to terminal") { focused("AXTextField", "Terminal") }
        try key(code)
        try check(round + " terminal receives Ctrl+" + ["C", "A", "B"][index]) {
            fm.fileExists(atPath: root.appendingPathComponent("ok-1-\(index)").path)
        }
        try key(18)
        try editor(round + " Ctrl+1 from terminal")
    }
    try key(14, cmdShift)
    try check("Ctrl+Shift+E selects active file") { focused("AXRow", file.lastPathComponent) }
    try key(120, .maskSecondaryFn)
    try check("F2 rename") { focused("AXTextField", "Type file name", value: file.lastPathComponent) }
    try key(53, [])
    try check("Escape cancels rename") { focused("AXRow", file.lastPathComponent) }
    try key(36, [])
    try editor("Enter opens selected file")
    try key(14, cmdShift)
    try check("Explorer refocused") { focused("AXRow", file.lastPathComponent) }
    try key(120, .maskSecondaryFn)
    try check("rename field") { focused("AXTextField", "Type file name", value: file.lastPathComponent) }
    try key(7, [])
    try check("rename preserves extension") { focused("AXTextField", "Type file name", value: "x.txt") }
    try key(36, [])
    let renamed = file.deletingLastPathComponent().appendingPathComponent("x.txt")
    try check("Enter confirms rename on disk") {
        !fm.fileExists(atPath: file.path) && (try? String(contentsOf: renamed, encoding: .utf8)) == original
    }
}

// Launch one scratch file with an isolated user-data directory. Only the
// bundled test probe is configured as a shell in this temporary profile.
func editor(_ codium: Bool, nano: Bool = false, daily: Bool = false, clicks: Bool = false, focus: Bool = false) throws {
    let relative = codium ? "VSCodium.app/Contents/MacOS/VSCodium"
                          : "Visual Studio Code.app/Contents/MacOS/Code"
    let paths = [fm.homeDirectoryForCurrentUser.appendingPathComponent("Applications"),
                 URL(fileURLWithPath: "/Applications")]
    guard let executable = paths.map({ $0.appendingPathComponent(relative) })
            .first(where: { fm.isExecutableFile(atPath: $0.path) }),
          let resources = Bundle.main.resourceURL else { throw Failure() }
    let profile = root.appendingPathComponent("profile")
    let user = profile.appendingPathComponent("User")
    try fm.createDirectory(at: user, withIntermediateDirectories: true)
    try fm.copyItem(at: resources.appendingPathComponent(nano ? "nano.json" : "vscode-keybindings.json"),
                    to: user.appendingPathComponent("keybindings.json"))
    let folder = focus ? root.appendingPathComponent("project") : root
    if focus { try fm.createDirectory(at: folder, withIntermediateDirectories: false) }
    let file = folder.appendingPathComponent(id + (daily ? ".js" : ".txt"))
    let original = clicks ? "const exampleReferenceToAlpha = 1;\nexampleReferenceToAlpha" :
        daily ? "const alpha = 1;\nconst beta = alpha;" : "alpha beta gamma"
    try original.write(to: file, atomically: true, encoding: .utf8)
    let files = nano ? ["nano_probe.py", "check-terminal-sessions"] : ["editor_probe.py", "check-terminal"]
    for name in files {
        try fm.copyItem(at: resources.appendingPathComponent(name), to: root.appendingPathComponent(name))
    }
    let probe = root.appendingPathComponent(files[0])
    var settings: [String: Any] = [
        "workbench.startupEditor": "none", "window.title": daily ? id + " ${activeEditorShort}" : id, "update.mode": "none",
        "telemetry.telemetryLevel": "off", "chat.disableAIFeatures": true,
        // This profile opens only the generated text fixture, with
        // extensions disabled. The test shell must start unattended.
        "security.workspace.trust.enabled": false,
        "terminal.integrated.profiles.osx": [
            "Test": ["path": "/bin/bash", "args": [
                "--noprofile", "--norc", "-c", "exec /usr/bin/python3 -I \"$@\"",
                "probe", probe.path, root.path
            ]]
        ],
        "terminal.integrated.defaultProfile.osx": "Test",
        "terminal.integrated.shellIntegration.enabled": false,
        "terminal.integrated.confirmOnExit": "never",
        "terminal.integrated.enablePersistentSessions": false,
        "window.restoreWindows": "none", "files.hotExit": "off"
    ]
    if clicks { settings["editor.accessibilitySupport"] = "on" }
    if daily {
        // Only a manual Ctrl+Space should complete the test prefix.
        settings["editor.quickSuggestions"] = false
    }
    try JSONSerialization.data(withJSONObject: settings).write(
        to: user.appendingPathComponent("settings.json"))
    let p = Process()
    p.executableURL = executable
    p.arguments = ["--user-data-dir=" + profile.path, "--disable-extensions",
                   "--extensions-dir=" + root.appendingPathComponent("extensions").path,
                   "--skip-welcome", "--skip-release-notes", "--new-window", file.path]
    if focus { p.arguments?.append(folder.path) }
    if clicks || focus { p.arguments?.append("--force-renderer-accessibility") }
    p.standardOutput = FileHandle.nullDevice
    p.standardError = FileHandle.nullDevice
    try p.run()
    defer { closeFixture(p) }
    let target = Target(pid: p.processIdentifier)
    try check("isolated editor", attempts: 200) { target.title().contains(id) }
    pauseFor(2)
    func exists(_ name: String) -> Bool {
        fm.fileExists(atPath: root.appendingPathComponent(name).path)
    }
    let arrow: CGEventFlags = [.maskSecondaryFn, .maskNumericPad]
    if nano {
        let data = try Data(contentsOf: resources.appendingPathComponent("nano.keys"))
        try target.key(id, 50, .maskControl)
        for shell in ["bash", "zsh"] {
            try check(shell + " terminal ready") { exists("ready-" + shell) }
            pauseFor(0.7)
            try nanoKeys(target, data)
            try check(shell + " GNU nano saved edits") { exists("ok-" + shell) }
        }
        return
    }
    func save(_ name: String, _ expected: String) throws {
        try target.key(id, 1)
        try check(name) { (try? String(contentsOf: file, encoding: .utf8)) == expected }
    }
    if clicks {
        try editorClicks(target, original, save)
        return
    }
    if daily {
        try dailyEditor(target, file, original, save)
        return
    }
    if focus { return try editorFocus(target, file, original) }
    func edit() throws {
        try target.key(id, 119, arrow)
        try target.key(id, 123, arrow.union(.maskCommand))
        try target.key(id, 7, [])
        try save("word movement", "alpha beta xgamma")
        try target.key(id, 6)
        try save("undo", original)
    }
    try edit()
    try target.key(id, 16)
    try save("redo", "alpha beta xgamma")
    try target.key(id, 6)
    try save("restore", original)
    try target.key(id, 125, arrow.union([.maskAlternate, .maskShift]))
    try save("duplicate line", original + "\n" + original)
    try target.key(id, 119, arrow)
    try target.key(id, 7, [])
    try save("edit duplicate", original + "\n" + original + "x")
    try target.key(id, 126, arrow.union(.maskAlternate))
    try save("move up", original + "x\n" + original)
    try target.key(id, 125, arrow.union(.maskAlternate))
    try save("move down", original + "\n" + original + "x")
    try target.key(id, 40, [.maskCommand, .maskShift])
    try save("delete line", original)
    pauseFor(0.6)
    try target.key(id, 50, .maskControl)
    try check("terminal opens") { exists("ready-1") }
    pauseFor(0.5)
    let labels = Array("CABDEFGHIJKLMNOPQRSTUVWXYZ").map { "Ctrl+" + String($0) } +
        ["Ctrl+Shift+6", "Ctrl+Backspace", "Delete", "Ctrl+Delete", "Home", "End",
         "Ctrl+Up", "Ctrl+Down", "Ctrl+Right", "Ctrl+Left", "Alt+B", "Alt+F", "Ctrl+Space"]
    var keys: [(CGKeyCode, CGEventFlags)] = letters.map { ($0, .maskCommand) }
    keys[9] = (38, .maskControl)
    keys += [(22, [.maskCommand, .maskShift]), (51, .maskCommand),
             (117, .maskSecondaryFn), (117, [.maskCommand, .maskSecondaryFn]),
             (115, arrow), (119, arrow)]
    for code: CGKeyCode in [126, 125, 124, 123] {
        keys.append((code, arrow.union(.maskCommand)))
    }
    keys += [(11, .maskAlternate), (3, .maskAlternate)]
    keys.append((49, [.maskCommand, .maskAlternate, .maskShift]))
    for (index, key) in keys.enumerated() {
        try target.key(id, key.0, key.1)
        try check("terminal bytes " + labels[index]) { exists("ok-1-\(index)") }
    }
    try target.key(id, 50, .maskControl)
    pauseFor(0.6)
    try edit()
    try target.key(id, 50, .maskControl)
    pauseFor(0.7)
    try target.key(id, 17, [.maskCommand, .maskShift])
    try check("second terminal") { exists("ready-2") }
    try target.key(id, 8)
    try check("second terminal Ctrl+C") { exists("ok-2-0") }
    // Prove the active terminal changed by checking which PTY got the next byte.
    try target.key(id, 116, arrow.union(.maskCommand))
    pauseFor(0.35)
    try target.key(id, 8)
    try check("Ctrl+PageUp returns to first terminal") { exists("ok-1-\(keys.count)") }
    try target.key(id, 121, arrow.union(.maskCommand))
    pauseFor(0.35)
    try target.key(id, 0)
    try check("Ctrl+PageDown returns to second terminal") { exists("ok-2-1") }
    try target.key(id, 13, [.maskCommand, .maskShift])
    pauseFor(0.7)
    try target.key(id, 14)
    try check("Ctrl+Shift+W closes second terminal") { exists("ok-1-\(keys.count + 1)") }
    try target.key(id, 13, [.maskCommand, .maskControl, .maskShift])
    try check("Alt+F4 closes the window from terminal focus") {
        if !p.isRunning { return true }
        let app = AXUIElementCreateApplication(target.pid)
        return (attr(app, "AXWindows") as? [AXUIElement])?.isEmpty == true
    }
}

// AppKit routes file panels through a separate service. Session events
// reach the panel only while this test process owns the key window.
func panels() throws {
    let app = NSApplication.shared
    app.setActivationPolicy(.regular)
    app.finishLaunching()
    app.activate(ignoringOtherApps: true)
    let target = Target(pid: ProcessInfo.processInfo.processIdentifier)
    let ax = AXUIElementCreateApplication(target.pid)
    func pump(_ duration: Double) {
        let until = Date(timeIntervalSinceNow: duration)
        while Date() < until {
            if let event = app.nextEvent(matching: .any, until: until, inMode: .default, dequeue: true) {
                app.sendEvent(event)
            }
        }
    }
    for save in [true, false] {
        let kind = save ? "Save" : "Open"
        let parent = root.appendingPathComponent(kind)
        try fm.createDirectory(at: parent, withIntermediateDirectories: false)
        let dir = parent.appendingPathComponent("start")
        try fm.createDirectory(at: dir, withIntermediateDirectories: false)
        let panel = save ? NSSavePanel() : NSOpenPanel()
        panel.title = id
        panel.directoryURL = dir
        panel.canCreateDirectories = true
        if save { panel.nameFieldStringValue = "alpha beta" }
        var response: NSApplication.ModalResponse?
        panel.begin { response = $0 }
        defer { if response == nil { panel.cancel(nil) } }
        func inside(_ place: URL) -> Bool {
            app.isActive && panel.isVisible && response == nil &&
                panel.directoryURL?.resolvingSymlinksInPath().path == place.resolvingSymlinksInPath().path
        }
        func wait(_ label: String, _ matches: () -> Bool) throws {
            for _ in 0..<50 {
                pump(0.1)
                if matches() { log("PASS " + kind + " " + label); return }
            }
            log("FAIL " + kind + " " + label)
            throw Failure()
        }
        func send(_ code: CGKeyCode, _ flags: CGEventFlags, in place: URL) throws {
            guard inside(place), panel.isKeyWindow, target.title() == id else { throw Failure() }
            for down in [true, false] {
                guard let event = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: down)
                    else { throw Failure() }
                event.flags = flags
                event.post(tap: .cgSessionEventTap)
            }
            pump(0.3)
        }
        try wait("scratch directory") { inside(dir) && panel.isKeyWindow && target.title() == id }
        pump(0.5)
        if save {
            try send(124, [.maskCommand, .maskNumericPad, .maskSecondaryFn], in: dir)
            try send(51, .maskAlternate, in: dir)
            try wait("Ctrl+Backspace in filename") { panel.nameFieldStringValue == "alpha " }
            try send(7, [], in: dir)
            try wait("type in filename") { panel.nameFieldStringValue == "alpha x" }
        }
        try send(126, [.maskCommand, .maskNumericPad, .maskSecondaryFn], in: dir)
        try wait("Command+Up returns to parent") { inside(parent) && panel.isKeyWindow && target.title() == id }
        try send(45, [.maskCommand, .maskShift], in: parent)
        func newFolder() -> (AXUIElement, AXUIElement)? {
            guard inside(parent), let focused = attr(ax, "AXFocusedUIElement") else { return nil }
            let field = focused as! AXUIElement
            guard attr(field, "AXRole") as? String == "AXTextField",
                  let container = attr(field, "AXParent") else { return nil }
            let sheet = container as! AXUIElement
            guard attr(sheet, "AXRole") as? String == "AXSheet",
                  let button = attr(sheet, "AXDefaultButton") else { return nil }
            return (field, button as! AXUIElement)
        }
        try wait("Ctrl+Shift+N opens New Folder") { newFolder() != nil }
        guard let (input, button) = newFolder(),
              let name = attr(input, "AXValue") as? String, !name.isEmpty,
              !name.contains("/"), name != ".", name != ".." else { throw Failure() }
        let child = parent.appendingPathComponent(name)
        guard !fm.fileExists(atPath: child.path), inside(parent) else { throw Failure() }
        guard attr(button, "AXTitle") as? String == "Create",
              NSWorkspace.shared.frontmostApplication?.processIdentifier == target.pid,
              let (current, action) = newFolder(), CFEqual(input, current), CFEqual(button, action),
              attr(current, "AXValue") as? String == name else { throw Failure() }
        for down in [true, false] {
            guard let event = CGEvent(keyboardEventSource: nil, virtualKey: 36, keyDown: down)
                else { throw Failure() }
            event.flags = []
            event.post(tap: .cgSessionEventTap)
        }
        try wait("enter created folder") { inside(child) && fm.fileExists(atPath: child.path) }
        panel.cancel(nil)
        try wait("cancel panel") { response == .cancel }
    }
}

func run() throws {
    let args = CommandLine.arguments
    let pasteModes = ["textedit", "chrome-editing", "chrome-beta-editing", "brave-editing",
                      "safari-editing", "firefox-editing"]
    let modes = pasteModes + ["dialogs", "finder-views", "finder-clicks", "code-clicks", "codium-clicks",
                              "chrome-clicks", "chrome-beta-clicks", "brave-clicks",
                              "safari-tabs", "firefox-tabs", "finder", "finder-editing",
                              "chrome", "chrome-beta", "brave", "terminal", "terminal-linux",
                              "code", "codium", "code-focus", "codium-focus", "code-nano", "codium-nano", "code-daily", "codium-daily"]
    let paste = args.count == 4 && args[3] == "--replace-clipboard" && pasteModes.contains(args[1])
    guard args.count == 3 || paste, modes.contains(args[1]), UUID(uuidString: args[2]) != nil
        else { throw Failure() }
    log("Testing " + args[1] + " " + args[2])
    guard AXIsProcessTrusted() else {
        log("Accessibility permission required for Linux Keyboard Check")
        throw Failure()
    }
    try fm.createDirectory(at: root, withIntermediateDirectories: false,
                           attributes: [.posixPermissions: 0o700])
    defer { try? fm.removeItem(at: root) }
    switch args[1] {
    case "firefox-tabs", "safari-tabs": try browserTabs(safari: args[1] == "safari-tabs")
    case "finder": try finder()
    case "dialogs": try panels()
    case "finder-views": try finderViews()
    case "finder-clicks": try finderClicks()
    case "code-clicks", "codium-clicks": try editor(args[1] == "codium-clicks", daily: true, clicks: true)
    case "textedit" where paste: try textEditPaste()
    case "finder-editing", "textedit": try nativeEditing(args[1] == "finder-editing")
    case "chrome", "chrome-beta", "brave", "chrome-clicks", "chrome-beta-clicks", "brave-clicks":
        try chromium(args[1])
    case "chrome-editing", "chrome-beta-editing", "brave-editing", "safari-editing", "firefox-editing": try browserEditing(args[1], paste: paste)
    case "code", "codium": try editor(args[1] == "codium")
    case "code-focus", "codium-focus": try editor(args[1] == "codium-focus", focus: true)
    case "code-daily", "codium-daily": try editor(args[1] == "codium-daily", daily: true)
    case "code-nano", "codium-nano": try editor(args[1] == "codium-nano", nano: true)
    default: try terminal(args[2], linuxKeys: args[1] == "terminal-linux")
    }
    log("Finished")
}

do { try run() } catch { log("STOP check did not finish"); exit(1) }
