// Optional GUI tests. Send fixed macOS outputs directly to a fixture's PID.
// No global event tap, keyboard recording, clipboard access or permission changes.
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

func check(_ name: String, _ matches: () -> Bool) throws {
    for _ in 0..<80 {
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

    func key(_ expected: String, _ code: CGKeyCode, _ flags: CGEventFlags = .maskCommand) throws {
        guard !expected.isEmpty, title().contains(expected) else {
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

func chrome() throws {
    let p = Process()
    let profile = root.appendingPathComponent("profile")
    var pages = [String]()
    for i in 1...3 {
        let page = root.appendingPathComponent("tab\(i).html")
        let html = """
            <!doctype html><title>\(id)-\(i)</title>
            <script>
            const initial = innerWidth;
            function update() {
              document.title = '\(id)-\(i)' + location.hash + (innerWidth < initial-30 ? '-zoom' : '');
            }
            onhashchange = onresize = update;
            addEventListener('keydown', e => { if (e.key == 'x') location.hash = 'page2'; });
            </script>
            """
        try html.write(to: page, atomically: true, encoding: .utf8)
        pages.append(page.absoluteString)
    }
    p.executableURL = URL(fileURLWithPath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    p.arguments = ["--user-data-dir=" + profile.path, "--no-first-run", "--no-default-browser-check",
                   "--disable-sync", "--disable-background-networking", "--force-renderer-accessibility",
                   "--new-window"] + pages
    p.standardOutput = FileHandle.nullDevice
    p.standardError = FileHandle.nullDevice
    try p.run()
    defer { closeFixture(p) }
    let b = Target(pid: p.processIdentifier)
    try check("local fixtures") { b.title().contains(id) }
    pauseFor(1)
    try b.key(id, 19)
    try check("select second tab") { b.title().contains(id + "-2") }
    try b.key(id, 18)
    try check("select first tab") { b.title().contains(id + "-1") }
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
    try b.key(id, 37)
    try check("address field") {
        guard let value = attr(AXUIElementCreateApplication(b.pid), "AXFocusedUIElement") else { return false }
        let field = value as! AXUIElement
        return attr(field, "AXRole") as? String == "AXTextField"
            && (attr(field, "AXValue") as? String ?? "").contains("tab1.html")
    }
    try b.key(id, 53, [])
    try b.key(id, 19)
    let pageMods: CGEventFlags = [.maskControl, .maskShift, .maskSecondaryFn, .maskNumericPad]
    try b.key(id, 116, pageMods)
    try b.key(id, 18)
    try check("move tab left") { b.title().contains(id + "-2") }
    try b.key(id, 121, pageMods)
    try b.key(id, 18)
    try check("move tab right") { b.title().contains(id + "-1") }
    try b.key(id, 32, [.maskCommand, .maskAlternate])
    try check("source tab") { b.title().contains("tab1.html") }
}

// ANSI C, A, B, D ... Z, with interrupt first.
let letters: [CGKeyCode] = [8, 0, 11, 2, 14, 3, 5, 4, 34, 38, 40, 37, 46,
                                45, 31, 35, 12, 15, 1, 17, 32, 9, 13, 7, 16, 6]

// Run only with scripts/check-terminal --desktop. The receiver changes
// its title after verifying each complete byte sequence in raw mode.
func terminal(_ token: String, linuxKeys: Bool) throws {
    let allowed = ["com.apple.Terminal", "com.googlecode.iterm2", "com.mitchellh.ghostty",
                   "com.github.wez.wezterm", "org.alacritty", "io.alacritty", "com.alacritty",
                   "net.kovidgoyal.kitty", "co.zeit.hyper"]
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

// Launch one scratch file with an isolated user-data directory. Only the
// bundled test probe is configured as a shell in this temporary profile.
func editor(_ codium: Bool, nano: Bool = false) throws {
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
    let file = root.appendingPathComponent(id + ".txt")
    let original = "alpha beta gamma"
    try original.write(to: file, atomically: true, encoding: .utf8)
    let files = nano ? ["nano_probe.py", "check-terminal-sessions"] : ["editor_probe.py", "check-terminal"]
    for name in files {
        try fm.copyItem(at: resources.appendingPathComponent(name), to: root.appendingPathComponent(name))
    }
    let probe = root.appendingPathComponent(files[0])
    let settings: [String: Any] = [
        "workbench.startupEditor": "none", "window.title": id, "update.mode": "none",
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
    try JSONSerialization.data(withJSONObject: settings).write(
        to: user.appendingPathComponent("settings.json"))
    let p = Process()
    p.executableURL = executable
    p.arguments = ["--user-data-dir=" + profile.path, "--disable-extensions",
                   "--extensions-dir=" + root.appendingPathComponent("extensions").path,
                   "--skip-welcome", "--skip-release-notes", "--new-window", file.path]
    p.standardOutput = FileHandle.nullDevice
    p.standardError = FileHandle.nullDevice
    try p.run()
    defer { closeFixture(p) }
    let target = Target(pid: p.processIdentifier)
    try check("isolated editor") { target.title().contains(id) }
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
         "Ctrl+Up", "Ctrl+Down", "Ctrl+Right", "Ctrl+Left", "Ctrl+Space"]
    var keys: [(CGKeyCode, CGEventFlags)] = letters.map { ($0, .maskCommand) }
    keys[9] = (38, .maskControl)
    keys += [(22, [.maskCommand, .maskShift]), (51, .maskCommand),
             (117, .maskSecondaryFn), (117, [.maskCommand, .maskSecondaryFn]),
             (115, arrow), (119, arrow)]
    for code: CGKeyCode in [126, 125, 124, 123] {
        keys.append((code, arrow.union(.maskCommand)))
    }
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
}

func run() throws {
    let args = CommandLine.arguments
    guard args.count == 3, ["finder", "chrome", "terminal", "terminal-linux", "code", "codium", "code-nano", "codium-nano"].contains(args[1]), UUID(uuidString: args[2]) != nil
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
    case "finder": try finder()
    case "chrome": try chrome()
    case "code", "codium": try editor(args[1] == "codium")
    case "code-nano", "codium-nano": try editor(args[1] == "codium-nano", nano: true)
    default: try terminal(args[2], linuxKeys: args[1] == "terminal-linux")
    }
    log("Finished")
}

do { try run() } catch { log("STOP check did not finish"); exit(1) }
