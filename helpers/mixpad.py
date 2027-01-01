"""THE EYE AND THE HAND FOR CQ MIXPAD (Marko, 27.10.2026: "actions should be able to open CQ Mixpad and change settings
in the mixer, in this case multi-track streaming, and anything else we need in the future").

MixPad (Qt/QML) draws its own buttons: no accessibility tree (MANTRA_MANIFEST cq-mixer-virtual-soundcheck.md). So the
eye photographs MixPad's window (screencapture -l, the window only) and reads every word on it with macOS Vision; the
hand clicks a word's centre (a click by Macro Recorder under the input guard, the pointer put back where it was; no guard = exit 3). Every macro that touches the mixer
goes through here.

    python3 mixpad.py open            MixPad running, its window id and frame
    python3 mixpad.py words           every word seen, with its point on the screen
    python3 mixpad.py click <word>    click the first word that matches (case not minded)
    python3 mixpad.py shot <file>     the window's picture
"""
import os, subprocess, sys, time

import Quartz
import Vision
from Foundation import NSURL

APP = "CQ MixPad 1.2.2"
OWNER = "CQ MixPad"


def _hand():
    """every click and key goes through MACRO_SKILLS/tools/hand.py: no input guard = exit 3, nothing posted (1.1.2027)"""
    d = os.path.expanduser("~/Developer/MACRO_SKILLS/tools")
    if d not in sys.path:
        sys.path.append(d)
    try:
        import hand
    except ImportError:
        print("BLOCKED, nothing clicked or typed: MACRO_SKILLS/tools/hand.py is missing", file=sys.stderr)
        raise SystemExit(3)
    return hand


def window():
    """MixPad's main window, the one named "CQMixpad": (id, x, y, w, h) in screen points, or None. (Beside it MixPad
    keeps unnamed full-screen and menu-bar windows of the same owner: never those.)"""
    for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionAll, Quartz.kCGNullWindowID) or []:
        if str(w.get("kCGWindowOwnerName", "")).startswith(OWNER) and w.get("kCGWindowName") == "CQMixpad":
            b = w["kCGWindowBounds"]
            return (w["kCGWindowNumber"], b["X"], b["Y"], b["Width"], b["Height"])
    return None


def macbook():
    """the MacBook Pro's own screen in Quartz points (x, y, w, h): the built-in display, never the BenQ
    (Marko, 27.10.2026: "Please do all your testing now on the MacBook Pro screen, not on the BenQ")"""
    ids = Quartz.CGGetActiveDisplayList(16, None, None)[1]
    for d in ids:
        if Quartz.CGDisplayIsBuiltin(d):
            b = Quartz.CGDisplayBounds(d)
            return b.origin.x, b.origin.y, b.size.width, b.size.height
    b = Quartz.CGDisplayBounds(Quartz.CGMainDisplayID())
    return b.origin.x, b.origin.y, b.size.width, b.size.height


def on_macbook(w=None):
    w = w or window()
    x, y, mw, mh = macbook()
    return bool(w) and x <= w[1] + w[3] / 2 < x + mw


def rectangle(action):
    """a Rectangle action on the window in front (Marko, 27.10.2026: "Please don't drag ... windows through the
    screens. You can snap everything very quickly. Use this as much as you can. Rectangle.")"""
    subprocess.run(["/usr/bin/open", "-g", f"rectangle://execute-action?name={action}"], capture_output=True)
    time.sleep(0.9)


def place():
    """MixPad on the MacBook Pro screen, maximized by Rectangle, so the eye can see it. Native full screen is left
    first (Rectangle cannot snap a full-screen space; a space that is not showing photographs empty)."""
    with _hand().held("CQ MixPad: its window"):
        return _place()


def _place():
    front()
    subprocess.run(["/usr/bin/osascript", "-e", f'''tell application "System Events" to tell process "{APP}"
  if (count of windows) > 0 then
    if value of attribute "AXFullScreen" of window 1 then set value of attribute "AXFullScreen" of window 1 to false
  end if
end tell'''], capture_output=True)
    time.sleep(0.5)
    for _ in range(3):
        if on_macbook():
            break
        front(); rectangle("next-display")
    front(); rectangle("maximize")
    return window()


def running():
    return subprocess.run(["/usr/bin/pgrep", "-f", APP + ".app/Contents/MacOS"], capture_output=True).returncode == 0


def open_app(wait=20):
    if not running() or not window():
        with _hand().held("CQ MixPad: open"):
            subprocess.run(["/usr/bin/open", "/Applications/" + APP + ".app"])
    end = time.time() + wait
    while time.time() < end:
        w = window()
        if w:
            time.sleep(1.5)       # the QML page draws a moment after the window appears
            return place()
        time.sleep(0.5)
    return None


def front():
    with _hand().held("CQ MixPad: to the front"):
        subprocess.run(["/usr/bin/osascript", "-e", f'tell application "/Applications/{APP}.app" to activate'], capture_output=True)
        time.sleep(0.6)


def shot(path=None):
    w = window()
    if not w:
        return None, None
    path = path or os.path.join(os.environ.get("TMPDIR", "/tmp"), f"mixpad-{os.getpid()}.png")
    subprocess.run(["/usr/sbin/screencapture", "-x", "-o", "-l", str(w[0]), path], capture_output=True)
    return (path if os.path.exists(path) else None), w


def read(keep=False):
    """[(text, x, y, box)]: each line Vision reads, its centre in screen points, and its box in the picture
    (0..1, origin top left); keep=True also gives the picture's path (the caller removes it)"""
    path, w = shot()
    if not path:
        return ([], None) if keep else []
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    req.setUsesLanguageCorrection_(False)
    h = Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(path), None)
    h.performRequests_error_([req], None)
    out = []
    for r in req.results() or []:
        c = r.topCandidates_(1)[0]
        bb = r.boundingBox()          # 0..1, origin bottom left
        box = (bb.origin.x, 1 - bb.origin.y - bb.size.height, bb.size.width, bb.size.height)
        x = w[1] + (box[0] + box[2] / 2) * w[3]
        y = w[2] + (box[1] + box[3] / 2) * w[4]
        out.append((str(c.string()), round(x), round(y), box))
    if keep:
        return out, path
    os.remove(path)
    return out


def words():
    return [s[:3] for s in read()]


def lit(text):
    """True when the word is drawn in MixPad's green (the chosen one of a pair: Stereo / Multitrack, 48 / 96 kHz),
    False when it is grey or white, None when the word is not seen"""
    seen, path = read(keep=True)
    if not path:
        return None
    try:
        s = find(text, seen)
        if not s:
            return None
        from AppKit import NSBitmapImageRep
        rep = NSBitmapImageRep.imageRepWithContentsOfFile_(path)
        W, H = rep.pixelsWide(), rep.pixelsHigh()
        bx, by, bw, bh = s[3]
        green = ink = 0
        for i in range(24):
            for j in range(8):
                c = rep.colorAtX_y_(int((bx + bw * (i + .5) / 24) * W), int((by + bh * (j + .5) / 8) * H))
                r, g, b = c.redComponent(), c.greenComponent(), c.blueComponent()
                if max(r, g, b) < 0.35:
                    continue                      # the background, not the letters
                ink += 1
                if g > r + 0.2 and g > b - 0.05:
                    green += 1
        return ink > 0 and green / ink > 0.4
    finally:
        os.remove(path)


def find(text, seen=None):
    t = text.lower()
    seen = words() if seen is None else seen
    exact = [s for s in seen if s[0].strip().lower() == t]
    return (exact or [s for s in seen if t in s[0].lower()] or [None])[0]


def click_at(x, y):
    back = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
    _hand().macro("Click %d, %d\nSleep 100\nMouseMove %d, %d" % (round(x), round(y), round(back[0]), round(back[1])), "CQ MixPad: a click")


def click(text, seen=None):
    """front, find, click; True when the word was there"""
    front()
    s = find(text, seen)
    if not s:
        return False
    click_at(s[1], s[2])
    time.sleep(1.2)
    return True


def pid():
    out = subprocess.run(["/usr/bin/pgrep", "-f", APP + ".app/Contents/MacOS"], capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else None


def keys(code, flags=0):
    """one key to MixPad's own process, never to the app in front (MANTRA_MANIFEST no-keystrokes: System Events
    keystrokes once landed in iTerm2)"""
    p = pid()
    with _hand().held("CQ MixPad: a key"):       # posted to a process: the lock lets it through
        for down in (True, False):
            e = Quartz.CGEventCreateKeyboardEvent(None, code, down)
            Quartz.CGEventSetFlags(e, flags)
            Quartz.CGEventPostToPid(p, e)
            time.sleep(0.04)


def type_text(text):
    p = pid()
    with _hand().held("CQ MixPad: a name"):
        for ch in text:
            for down in (True, False):
                e = Quartz.CGEventCreateKeyboardEvent(None, 0, down)
                Quartz.CGEventKeyboardSetUnicodeString(e, len(ch), ch)
                Quartz.CGEventSetFlags(e, 0)
                Quartz.CGEventPostToPid(p, e)
                time.sleep(0.03)


# MARK: the steps a macro takes (each returns words for the macro's log; found 27.10.2026 on MixPad 1.2.2, CQ-12T)

def connect(unit="CQ12T", wait=20):
    """MixPad open on the MacBook Pro screen and connected. On its "Choose Unit" page: the mixer must be in the list
    (CQ12T_2225 here), it is chosen and Connect clicked. Returns (True, words) or (False, why)."""
    if not open_app():
        return False, "CQ MixPad did not open"
    seen = read()
    lost = ""
    if find("Connection lost", seen):         # the mixer restarted or was reset: Ok, then the unit list again
        click("Ok", seen); time.sleep(2); seen = read(); lost = "the connection had been lost; "
    if find("CONFIG", seen) and find("HOME", seen):
        return True, "CQ MixPad: already connected"
    if not find("Choose Unit", seen):
        return False, "CQ MixPad shows neither its unit list nor the mixer"
    u = find(unit, seen)
    if not u:
        time.sleep(3)        # MixPad finds mixers on the network by itself: one more look after a moment
        seen = read(); u = find(unit, seen)
        if not u:
            return False, f"no {unit} in CQ MixPad's list (same network? the mixer on?)"
    front(); click_at(u[1], u[2]); time.sleep(0.6)
    if not click("Connect"):
        return False, "CQ MixPad's Connect button was not seen"
    end = time.time() + wait
    while time.time() < end:
        time.sleep(1.5)
        seen = read()
        if find("CONFIG", seen) and find("HOME", seen):
            return True, f"CQ MixPad: {lost}{u[0]} in the list, Connect clicked, connected"
    return False, "CQ MixPad: Connect clicked, but the mixer's pages never came"


USB_TAB = (0.4525, 0.143)      # CONFIG's third tab is three icons (USB, SD, Bluetooth), no words: its place in the window


def usb_page():
    """CONFIG › USB / SD; True when its "Stream Mode" is seen"""
    if not click("CONFIG"):
        return False
    time.sleep(1)
    w = window(); front(); click_at(w[1] + USB_TAB[0] * w[3], w[2] + USB_TAB[1] * w[4]); time.sleep(1.2)
    return bool(find("Stream Mode"))


def stream_mode(want="Multitrack"):
    """CONFIG › USB / SD › Stream Mode: (was, now). "Multitrack" is 16 × 16 on USB; "Stereo" is two."""
    if not usb_page():
        return None, None
    other = "Stereo" if want == "Multitrack" else "Multitrack"
    was = want if lit(want) else other if lit(other) else None
    if was != want:
        click(want); time.sleep(1.5)
    return was, (want if lit(want) else other if lit(other) else None)


# CONFIG › INPUTS: the ten inputs in two rows of five, the icon's centre as a share of the window (27.10.2026)
INPUT_X = (0.2612, 0.3479, 0.4345, 0.5218, 0.6091)
INPUT_Y = (0.278, 0.483)
NAME_Y = (0.346, 0.553)          # the name under each icon
CQ_INPUTS = 10


def inputs_page():
    return click("CONFIG") and click("INPUTS") and bool(find("Input Source"))


def input_point(n, y=INPUT_Y):
    w = window()
    return w[1] + INPUT_X[(n - 1) % 5] * w[3], w[2] + y[(n - 1) // 5] * w[4]


def input_names(goto=True):
    """{1: "SvmVOC", ...}: the name under each input's icon on CONFIG › INPUTS (goto=False: the page is already there)"""
    if goto and not inputs_page():
        return None
    seen = read(); w = window(); out = {}
    for n in range(1, CQ_INPUTS + 1):
        x, y = input_point(n, NAME_Y)
        near = [s for s in seen if abs(s[1] - x) < 0.04 * w[3] and abs(s[2] - y) < 0.025 * w[4]]
        out[n] = near[0][0].strip() if near else ""
    return out


def cq_name(name):
    """a Live track name as the CQ keeps it: 6 characters, no "_" (cq-mixer-virtual-soundcheck.md). A word too long
    keeps its first letter and its consonants: "svemir VOC" → SvmVOC, "Mridangam Low" → MrdLow, "Mridangam" → Mrdngm"""
    words = [x for x in name.replace("_", " ").split() if x]
    if not words:
        return ""
    if len("".join(words)) <= 6:
        return "".join(words)
    short = lambda w: w[0] + "".join(c for c in w[1:] if c.lower() not in "aeiou")
    if len(words) == 1:
        return short(words[0])[:6]
    last = words[-1][:3] if len(words[-1]) > 3 else words[-1]
    first = short(words[0])[:6 - len(last)]
    first = first[0].upper() + first[1:]
    return (first + last)[:6]


def set_input_name(n, name):
    """input n's name through its Name/Colour dialog; True when MixPad shows it afterwards"""
    front(); click_at(*input_point(n)); time.sleep(0.8)
    b = find("Name/Colour")
    if not b:
        return False
    w = window(); click_at(b[1], b[2] + 0.044 * w[4]); time.sleep(1.0)
    f = find("Name:")
    if not f:
        return False
    click_at(f[1], f[2] + 0.05 * w[4]); time.sleep(0.3)
    keys(0, Quartz.kCGEventFlagMaskCommand); keys(51); type_text(name); time.sleep(0.3)
    if not click("Apply"):
        return False
    for _ in range(4):                  # MixPad draws the new name a moment after Apply
        time.sleep(0.8)
        if (input_names(goto=False) or {}).get(n) == name:
            return True
    return False


# CONFIG › INPUTS › Input Source: "Analogue" above, the SD | USB half below it (no words); the ST input's icon
SOURCE_ANALOGUE = (0.179, 0.892)
SOURCE_USB = (0.179, 0.937)
ST_ICON = (0.8425, 0.366)


def set_input_source(n, usb=True):
    """input n (1–10, or "ST") from USB/SD (usb=True: the computer plays on it) or Analogue; True when it reads so.
    Marko, 27.10.2026: "to be digital in and out for Ableton"."""
    w = window(); front()
    click_at(*(input_point(n) if n != "ST" else (w[1] + ST_ICON[0] * w[3], w[2] + ST_ICON[1] * w[4]))); time.sleep(0.8)
    a = lit("Analogue")
    if a is None:
        return False
    if a == usb:                        # Analogue lit while USB is wanted, or the other way
        x, y = SOURCE_USB if usb else SOURCE_ANALOGUE
        front(); click_at(w[1] + x * w[3], w[2] + y * w[4]); time.sleep(0.8)
        a = lit("Analogue")
    return a is not None and a != usb


# HOME › SCENES: the mixer's own memory (Marko, 27.10.2026: "store this configuration and load it instead of clicking
# every time"). A scene keeps the inputs' names and sources (proven: Analogue and a new name came back to USB and the
# old name on Recall). Ten rows "1)" … "10)", the name after the number; Recall asks "Continue?" → OK.
SCENE = "Live Multitrack"


def scenes_page():
    return click("HOME") and click("SCENES") and bool(find("Mixer Scenes"))


def scene_row(name, seen=None):
    seen = read() if seen is None else seen
    return next((x for x in seen if x[0].split(")", 1)[-1].strip().lower() == name.lower()), None)


def recall_scene(name=SCENE):
    """True when the scene was there and recalled; None when there is no such scene"""
    if not scenes_page():
        return False
    r = scene_row(name)
    if not r:
        return None
    front(); click_at(r[1], r[2]); time.sleep(0.8)
    if not click("Recall"):
        return False
    time.sleep(1.0)
    if not click("OK"):
        return False
    time.sleep(2.0)
    return True


def store_scene(name=SCENE):
    """the mixer as it is now kept in the scene of this name: overwritten when it is there, else in the first empty
    row, then renamed. True when the row reads the name afterwards."""
    if not scenes_page():
        return False
    seen = read(); r = scene_row(name, seen)
    if r:
        front(); click_at(r[1], r[2]); time.sleep(0.8)
        if not click("Overwrite"):
            return False
        time.sleep(1.0)
        if find("OK"): click("OK"); time.sleep(1.0)
        return bool(scene_row(name))
    empty = next((x for x in sorted(seen, key=lambda x: x[2]) if x[0].strip().rstrip(")").isdigit() and x[0].strip().endswith(")")), None)
    if not empty:
        return False
    front(); click_at(empty[1] + 150, empty[2]); time.sleep(0.8)
    if not click("Store New"):
        return False
    time.sleep(1.2)
    if not click("Rename"):
        return False
    time.sleep(1.0)
    f = find("Enter scene name")
    if not f:
        return False
    w = window(); click_at(f[1] - 0.03 * w[3], f[2] + 0.07 * w[4]); time.sleep(0.3)
    keys(0, Quartz.kCGEventFlagMaskCommand); keys(51); type_text(name); time.sleep(0.3)
    click("Ok"); time.sleep(1.0)
    return bool(scene_row(name))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "words"
    if cmd == "open":
        print(open_app() or "MixPad did not open")
    elif cmd == "words":
        for s in words():
            print(f"{s[1]:5} {s[2]:5}  {s[0]}")
    elif cmd == "click":
        print("clicked" if click(" ".join(sys.argv[2:])) else "not seen: " + " ".join(sys.argv[2:]))
    elif cmd == "connect":
        print(connect()[1])
    elif cmd == "stream":
        print(stream_mode(sys.argv[2] if len(sys.argv) > 2 else "Multitrack"))
    elif cmd == "names":
        print(input_names())
    elif cmd == "name":
        print(set_input_name(int(sys.argv[2]), sys.argv[3]))
    elif cmd == "source":
        print(set_input_source(sys.argv[2] if sys.argv[2] == "ST" else int(sys.argv[2]), sys.argv[3] != "analogue"))
    elif cmd == "recall":
        print(recall_scene(" ".join(sys.argv[2:]) or SCENE))
    elif cmd == "store":
        print(store_scene(" ".join(sys.argv[2:]) or SCENE))
    elif cmd == "lit":
        print(lit(" ".join(sys.argv[2:])))
    elif cmd == "shot":
        print(shot(sys.argv[2] if len(sys.argv) > 2 else None)[0])
