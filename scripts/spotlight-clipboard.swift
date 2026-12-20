// Open the macOS clipboard view without reading, storing or enabling history.
import AppKit
import ApplicationServices

// Check roles only. No search terms or clipboard values are queried.
private func appsReady(_ element: AXUIElement, depth: Int = 8) -> Bool {
    var role: CFTypeRef?
    AXUIElementCopyAttributeValue(element, "AXRole" as CFString, &role)
    if role as? String == "AXList" { return true }
    guard depth > 0 else { return false }
    var children: CFTypeRef?
    AXUIElementCopyAttributeValue(element, "AXChildren" as CFString, &children)
    return (children as? [AXUIElement] ?? []).prefix(16).contains {
        appsReady($0, depth: depth - 1)
    }
}

func openClipboard() -> Bool {
    guard ProcessInfo.processInfo.operatingSystemVersion.majorVersion >= 26 else { return false }
    let prompt = kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String
    guard AXIsProcessTrustedWithOptions([prompt: true] as CFDictionary) else { return false }

    let spotlight = URL(fileURLWithPath: "/System/Library/CoreServices/Spotlight.app")
    let route = URL(string: "spotlight://apps")!
    let workspace = NSWorkspace.shared
    guard workspace.urlForApplication(toOpen: route)?.path == spotlight.path,
          workspace.open(route) else { return false }

    // Spotlight is a floating panel. The previous app may still be frontmost.
    // Wait for the panel and address only the system process, never the active app.
    let deadline = ProcessInfo.processInfo.systemUptime + 3
    while ProcessInfo.processInfo.systemUptime < deadline {
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.05))
        guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.Spotlight")
            .first(where: { $0.bundleURL?.path == spotlight.path }) else { continue }
        let target = AXUIElementCreateApplication(app.processIdentifier)
        var windows: CFTypeRef?
        AXUIElementCopyAttributeValue(target, "AXWindows" as CFString, &windows)
        guard let panel = (windows as? [AXUIElement])?.first, appsReady(panel) else { continue }
        // The panel can appear before it accepts shortcuts.
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.18))
        guard let down = CGEvent(keyboardEventSource: nil, virtualKey: 21, keyDown: true),
              let up = CGEvent(keyboardEventSource: nil, virtualKey: 21, keyDown: false),
              !app.isTerminated else { return false }
        for event in [down, up] {
            event.flags = .maskCommand
            event.postToPid(app.processIdentifier)
        }
        return true
    }
    return false
}

guard openClipboard() else { exit(1) }
// Allow delivery before this short-lived process exits.
RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.6))
