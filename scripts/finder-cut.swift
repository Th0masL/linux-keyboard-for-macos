// Optional Finder-only companion. Finder performs every copy and move.
import AppKit
import ApplicationServices

struct Cut {
    let count: Int
    let paths: Set<String>
    let started: TimeInterval

    func matches(_ current: Int, _ files: [URL], _ now: TimeInterval) -> Bool {
        current == count && now - started < 300 && !paths.isEmpty &&
        files.count == paths.count && files.allSatisfy(\.isFileURL) && Set(files.map(\.path)) == paths
    }
}

private func attribute(_ item: AXUIElement, _ name: String) -> CFTypeRef? {
    var result: CFTypeRef?
    guard AXUIElementCopyAttributeValue(item, name as CFString, &result) == .success else { return nil }
    return result
}

private func fileView(_ pid: pid_t) -> AXUIElement? {
    let app = AXUIElementCreateApplication(pid)
    AXUIElementSetMessagingTimeout(app, 0.05)
    guard let focus = attribute(app, "AXFocusedUIElement"),
          CFGetTypeID(focus) == AXUIElementGetTypeID() else { return nil }
    let item = focus as! AXUIElement
    AXUIElementSetMessagingTimeout(item, 0.05)
    guard let role = attribute(item, "AXRole") as? String,
          role == "AXList" || role == "AXOutline" else { return nil }
    return item
}

// Icon and gallery expose an image, column and list a filename field.
private func fileURL(_ item: AXUIElement, depth: Int) -> URL? {
    if let url = attribute(item, "AXURL") as? URL, url.isFileURL { return url }
    guard depth > 0 else { return nil }
    for child in attribute(item, "AXChildren") as? [AXUIElement] ?? [] {
        if let url = fileURL(child, depth: depth - 1) { return url }
    }
    return nil
}

private func selection(_ view: AXUIElement) -> Set<String>? {
    guard let items = (attribute(view, "AXSelectedRows") ?? attribute(view, "AXSelectedChildren"))
        as? [AXUIElement], !items.isEmpty else { return nil }
    var paths = Set<String>()
    let start = ProcessInfo.processInfo.systemUptime
    for item in items {
        guard ProcessInfo.processInfo.systemUptime - start < 0.12,
              let url = fileURL(item, depth: 2), paths.insert(url.path).inserted else { return nil }
    }
    return paths
}

final class FinderCut {
    private var tap: CFMachPort?
    private var pid: pid_t = 0
    private var pending: Cut?
    private var verified = false
    private var now: TimeInterval { ProcessInfo.processInfo.systemUptime }

    func attach() -> Bool {
        guard let finder = NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.finder").first
            else { return false }
        if pid == finder.processIdentifier, let port = tap, CFMachPortIsValid(port) { return true }
        pending = nil
        if let port = tap { CFMachPortInvalidate(port) }
        pid = finder.processIdentifier
        tap = CGEvent.tapCreateForPid(pid: pid, place: .headInsertEventTap, options: .defaultTap,
            eventsOfInterest: 1 << CGEventType.keyDown.rawValue, callback: { _, type, event, context in
                let helper = Unmanaged<FinderCut>.fromOpaque(context!).takeUnretainedValue()
                if type != .keyDown {
                    helper.pending = nil
                    if let tap = helper.tap { CGEvent.tapEnable(tap: tap, enable: true) }
                } else if !helper.handle(event) { return nil }
                return Unmanaged.passUnretained(event)
            }, userInfo: Unmanaged.passUnretained(self).toOpaque())
        guard let port = tap, let source = CFMachPortCreateRunLoopSource(nil, port, 0) else { return false }
        CFRunLoopAddSource(CFRunLoopGetMain(), source, .commonModes)
        CGEvent.tapEnable(tap: port, enable: true)
        return true
    }

    private func matches(_ cut: Cut) -> Bool {
        let board = NSPasteboard.general
        guard board.changeCount == cut.count, let items = board.pasteboardItems else { return false }
        let urls = items.compactMap { $0.string(forType: .fileURL).flatMap(URL.init(string:)) }
        return urls.count == items.count && cut.matches(board.changeCount, urls, now)
    }

    // Only arm a move if Finder copied precisely the selected URLs promptly.
    private func confirm(_ cut: Cut) {
        guard pending?.started == cut.started else { return }
        if now - cut.started >= 1 { pending = nil; return }
        if NSPasteboard.general.changeCount == cut.count - 1 {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.03) { self.confirm(cut) }
        } else if matches(cut) {
            verified = true
        } else { pending = nil }
    }

    func expire() {
        if let cut = pending, now - cut.started >= 300 ||
            (verified && NSPasteboard.general.changeCount != cut.count) { pending = nil }
    }

    private func handle(_ event: CGEvent) -> Bool {
        let key = event.getIntegerValueField(.keyboardEventKeycode)
        let mods = event.flags.intersection([.maskCommand, .maskControl, .maskAlternate, .maskShift])
        // Escape, copy or an explicit Move Item Here supersedes the last cut.
        if key == 53 || (mods.contains(.maskCommand) && (key == 8 || (key == 9 && mods != .maskCommand))) {
            pending = nil
        }
        guard mods == .maskCommand, key == 7 || key == 9,
              NSWorkspace.shared.frontmostApplication?.processIdentifier == pid else { return true }
        if key == 7 {
            pending = nil
            guard let view = fileView(pid) else { return true }
            guard let paths = selection(view) else { NSSound.beep(); return false }
            let cut = Cut(count: NSPasteboard.general.changeCount + 1, paths: paths, started: now)
            pending = cut
            verified = false
            event.setIntegerValueField(.keyboardEventKeycode, value: 8)
            DispatchQueue.main.async { self.confirm(cut) }
        } else if let cut = pending {
            pending = nil
            if fileView(pid) != nil && verified && matches(cut) { event.flags.insert(.maskAlternate) }
        }
        return true
    }
}

#if !FINDER_CUT_TEST
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let helper = FinderCut()
let prompt = kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String
guard AXIsProcessTrustedWithOptions([prompt: true] as CFDictionary) else { exit(1) }

let status = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
let menu = NSMenu()
let state = menu.addItem(withTitle: "", action: nil, keyEquivalent: "")
menu.addItem(withTitle: "Quit Finder Cut", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
status.menu = menu
@MainActor func refresh() {
    helper.expire()
    let active = helper.attach()
    status.button?.title = active ? "✂" : "✂!"
    state.title = active ? "Finder Cut is active" : "Waiting for Finder or Accessibility access"
}
DispatchQueue.main.async { refresh() }
Timer.scheduledTimer(withTimeInterval: 2, repeats: true) { _ in DispatchQueue.main.async { refresh() } }
app.run()
#endif
