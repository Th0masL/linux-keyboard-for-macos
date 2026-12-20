// Check ANSI key positions without changing the active macOS input source.
#include <Carbon/Carbon.h>
#include <stdio.h>
#include <string.h>

static int check_layout(const UCKeyboardLayout *layout, const char *name, int international) {
    const UInt16 keys[] = {kVK_ANSI_LeftBracket, kVK_ANSI_1, kVK_ANSI_Semicolon,
                           kVK_ANSI_5, kVK_ANSI_3, kVK_ANSI_A, kVK_ANSI_B,
                           kVK_ANSI_C, kVK_ANSI_D, kVK_ANSI_Grave};
    const char expected[] = "[1;53ABCD~";
    for (size_t i = 0; i < sizeof(keys) / sizeof(keys[0]); ++i) {
        UInt32 state = 0;
        UniChar chars[8];
        UniCharCount length = 0;
        UInt32 modifiers = i >= 5 ? (shiftKey >> 8) : 0;
        OSStatus status = UCKeyTranslate(layout, keys[i], kUCKeyActionDown, modifiers,
                                         40 /* ANSI */, 0, &state, 8, &length, chars);
        int dead = international && keys[i] == kVK_ANSI_Grave;
        if (status || (dead ? !state : (state || length != 1 || chars[0] != expected[i]))) {
            fprintf(stderr, "%s: unexpected translation for key %u (dead state %u)\n",
                    name, keys[i], (unsigned)state);
            return 1;
        }
    }
    printf("PASS %s terminal sequence keys\n", name);
    return 0;
}

int main(void) {
    const char *names[] = {"com.apple.keylayout.US", "com.apple.keylayout.ABC",
                           "com.apple.keylayout.USInternational-PC"};
    CFArrayRef sources = TISCreateInputSourceList(NULL, true);
    if (!sources) return 1;
    int failed = 0;
    for (size_t i = 0; i < sizeof(names) / sizeof(names[0]); ++i) {
        CFDataRef data = NULL;
        for (CFIndex j = 0; j < CFArrayGetCount(sources); ++j) {
            TISInputSourceRef source = (TISInputSourceRef)CFArrayGetValueAtIndex(sources, j);
            CFStringRef id = TISGetInputSourceProperty(source, kTISPropertyInputSourceID);
            char name[256];
            if (id && CFStringGetCString(id, name, sizeof(name), kCFStringEncodingUTF8)
                    && strcmp(name, names[i]) == 0) {
                data = TISGetInputSourceProperty(source, kTISPropertyUnicodeKeyLayoutData);
                break;
            }
        }
        if (!data) {
            fprintf(stderr, "Missing layout data for %s\n", names[i]);
            failed = 1;
        } else {
            failed |= check_layout((const UCKeyboardLayout *)CFDataGetBytePtr(data),
                                   names[i], i == 2);
        }
    }
    CFRelease(sources);
    return failed;
}
