"""Render check: render a mockup in headless Chromium and check what the browser computed against its look. No model.

    python3 -I render_check.py <docs/mockup.html> [--json <file>] [--shots <dir>] [--phone-shots <dir>] [--screens <dir>]
                               [--chromium <path>] [--look-shots <dir> --preview <guides/design/preview.html>]

The look's files are read from design/ beside the mockup (docs/design/tokens.json, tokens.css, components.css).
The page is rendered 390 and 1280 wide, light and dark, with script off as mockup-check renders it, and again
light with script on. A page that pins data-theme on <html> fails: a mockup follows the device's light or dark
setting. It is still switched to each render's mode, so its dark render is really dark. Every visible element's
computed colours, font, type size, line height, corner radius and shadow must be the look's for that mode (its
phone values up to the phone width); text and control edges must meet WCAG AA contrast on the colours drawn;
.btn keeps the desktop corner at 1280 and is a capsule at 390; icon buttons are circles; at 390 every link,
button and field is at least 44px each way with 8px between targets;
nothing is drawn over the middle of a link, button or field but a dialog or open menu over its page, and none
is cut in part by a box that hides its overflow; without script every section[id] is drawn and holds something
to see (text, an image, a control or a box that paints), and there is one;
nothing runs off the side of the screen or is cut off sideways; no emoji stands in for an icon; no decorative
gradient or blur; nothing is requested but files in the mockup's own folder, and tokens.css and components.css
are loaded. The page reaches no network (no WebRTC UDP either). Chromium keeps its sandbox; on Linux, where it
cannot start one (as root, or with user namespaces blocked), the check renders without it and says so.
Spacing is reported, not failed.
--shots saves a PNG of every section[id] at 390 and 1280 in light mode as <id>-<width>.png, after removing the
folder's old PNGs.
--phone-shots saves the first 844px a phone shows of every section, light, bars docked to the bottom of the
screen in place, as <id>-390-first.png, after removing the folder's old ones.
--screens saves the same PNGs as --shots in its own folder, and index.html beside them: one page for the founder
with every screen twice, in a browser window 1280 wide and in a phone outline 390 wide, each named by the mockup's
own link to it (the first outside that screen with text), else its first h1-h3, else its id, and a link to the
mockup. It removes the folder's old PNGs and index.html first, and writes the page whenever the render ran,
pass or FAIL.
--look-shots saves the look's own panel of the preview page, light, at 390 and 1280, as look-<width>-<n>.png,
one PNG per screen height: the reference a design reviewer compares the mockup with.
A section id must be a plain name (letters, digits, - and _), or it fails and gets no PNG; no PNG is written
through a link, and a shot folder is refused unless it lies inside the working folder with no link on the way to it.

Exit 0 pass; 1 FAIL (a rule broken, a missing mockup or a render error); 2 FAIL, not checked (Windows, no Chromium,
an unreadable token file, which is the look's and not the drawer's, or a fault in this checker). Every non-zero exit
prints FAIL.
CLARITY_CHROMIUM names a chrome-headless-shell; otherwise the newest Playwright chromium_headless_shell, then one on PATH.
It never starts a full browser app, and passes --use-mock-keychain --password-store=basic, so no prompt can appear.
"""
import base64
import glob
import html
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

WIDTHS = (390, 1280)
PHONE = (390, 844)  # the phone's first screen, for --shots
RENDERS = [(w, mode, False) for mode in ("light", "dark") for w in WIDTHS] + [(w, "light", True) for w in WIDTHS]
COLOR_RX = re.compile(r"(?:rgba?|color|hsla?|hwb|lab|lch|oklab|oklch)\([^()]*\)", re.I)
OUTSIDE_OK = ("file:", "data:", "blob:", "about:")
# A section id becomes part of a PNG name: only a plain name, so no id is ever a path.
PLAIN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}")


class NotChecked(Exception):
    """The page could not be checked for a reason that is not the page's: exit 2."""


class RenderError(Exception):
    """The page could not be rendered: exit 1."""


# ---------- Tokens ----------

def px(value):
    """A tokens.json length: a bare number is CSS pixels."""
    if isinstance(value, (int, float)):
        return float(value)
    m = re.fullmatch(r"\s*(-?[\d.]+)\s*(px|rem)?\s*", str(value))
    if not m:
        raise ValueError(f"not a length: {value!r}")
    return float(m.group(1)) * (16 if m.group(2) == "rem" else 1)


def parse_color(text):
    """rgb(), rgba(), color(srgb ...) or #hex to (r, g, b, a) with channels 0-255 and alpha 0-1; None if not one."""
    t = text.strip().lower()
    if t == "transparent":
        return (0.0, 0.0, 0.0, 0.0)
    m = re.fullmatch(r"#([0-9a-f]{3,8})", t)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return (float(int(h[0:2], 16)), float(int(h[2:4], 16)), float(int(h[4:6], 16)), a)
    m = re.fullmatch(r"rgba?\((.*)\)", t)
    if m:
        parts = [p for p in re.split(r"[\s,/]+", m.group(1).strip()) if p]
        if len(parts) not in (3, 4):
            return None
        rgb = [float(p[:-1]) * 2.55 if p.endswith("%") else float(p) for p in parts[:3]]
        a = parts[3] if len(parts) == 4 else "1"
        return (*rgb, float(a[:-1]) / 100 if a.endswith("%") else float(a))
    m = re.fullmatch(r"color\(srgb\s+(.*)\)", t)
    if m:
        parts = [p for p in re.split(r"[\s/]+", m.group(1).strip()) if p]
        if len(parts) not in (3, 4):
            return None
        rgb = [float(p) * 255 for p in parts[:3]]
        return (*rgb, float(parts[3]) if len(parts) == 4 else 1.0)
    return None


def hexof(c):
    s = "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in c[:3])
    return s if c[3] >= 0.995 else f"{s} at {c[3]:.2f}"


def split_top(text, sep=","):
    out, depth, cur = [], 0, ""
    for ch in text:
        depth += ch == "("
        depth -= ch == ")"
        if ch == sep and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def parse_shadow(text):
    """A box-shadow to a list of (inset, (x, y, blur, spread), colour); [] for none."""
    if text.strip() in ("none", ""):
        return []
    layers = []
    for layer in split_top(text):
        colors = COLOR_RX.findall(layer) or re.findall(r"#[0-9a-fA-F]{3,8}\b", layer)
        rest = layer
        for c in colors:
            rest = rest.replace(c, " ")
        inset = bool(re.search(r"\binset\b", rest))
        nums = [px(n) for n in re.findall(r"-?[\d.]+(?:px)?(?![\w%])", rest.replace("inset", " "))]
        nums += [0.0] * (4 - len(nums))
        layers.append((inset, tuple(nums[:4]), parse_color(colors[0]) if colors else None))
    return layers


class Look:
    """What tokens.json and components.css allow, per mode. A rule whose tokens the file lacks (a founder's own
    look in another shape) is skipped, and the report says so; only a file that is not a JSON object fails."""

    def __init__(self, design):
        path = design / "tokens.json"
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError) as error:  # the look's file, not the drawer's: never a finding for prd
            raise NotChecked(f"unreadable token file {path.name}: {error!r}")
        if not isinstance(data, dict):
            raise NotChecked(f"unreadable token file {path.name}: not a JSON object")
        self.skipped = {}  # rule: the tokens it needed and the file lacks

        def take(rule, need, read, default=None):
            try:
                return read()
            except (KeyError, TypeError, ValueError, AttributeError, IndexError):
                if rule:
                    self.skipped.setdefault(rule, need)
                return default

        def table(value):
            return value if isinstance(value, dict) else {}
        phone = table(data.get("phone"))
        self.slug = str(table(data.get("meta")).get("slug", ""))
        colors = take("colour", "color.light and color.dark",
                      lambda: {mode: {k: parse_color(v) for k, v in data["color"][mode].items()} for mode in ("light", "dark")})
        # A look's phone values replace its own up to the phone width (Clarity's grey ground).
        phone_colors = take(None, "", lambda: {mode: {k: parse_color(v) for k, v in table(table(phone.get("color")).get(mode)).items()}
                                                for mode in ("light", "dark")})
        if phone_colors is None or any(c is None for t in (colors or {}, phone_colors) for mode in t.values() for c in mode.values()):
            colors, phone_colors = None, {"light": {}, "dark": {}}
            self.skipped.setdefault("colour", "colours it can read")
        text = take("type size", "text", lambda: {k: px(v) for k, v in data["text"].items()})
        phone_text = take(None, "", lambda: {k: px(v) for k, v in table(phone.get("text")).items()}, {})
        # tokens.css sets the phone's text sizes in place of the look's own up to the phone width.
        self.sizes = sorted(set(text.values())) if text else None
        self.phone_sizes = sorted(set({**text, **phone_text}.values())) if text else None
        hero = take(None, "", lambda: re.findall(r"([\d.]+)rem", str(data["hero"]["size"])), [])
        self.hero = (px(hero[0] + "rem"), px(hero[-1] + "rem")) if hero else None
        leading = take("line height", "leading", lambda: {float(v) for v in data["leading"].values()})
        if leading is not None:
            leading |= take(None, "", lambda: {float(data["hero"]["leading"])}, set())
        self.radii = take("radius", "radius", lambda: sorted({px(v) for v in data["radius"].values()} | {0.0}))
        self.spaces = take(None, "", lambda: sorted({px(v) for v in data["space"].values()} | {0.0}), [0.0])
        self.space_named = take(None, "", lambda: {k: px(v) for k, v in data["space"].items()}, {})
        self.fonts = take("font", "font", lambda: {k: v for k, v in data["font"].items()})
        btn = take("button shape", "btn.radius", lambda: (data["btn"]["radius"], data["btn"])[1])
        phone_btn = table(phone.get("btn"))
        self.btn_desktop = self.btn_phone = self.icon_desktop = self.icon_phone = None
        if btn:
            self.btn_desktop = take("button shape", "btn.radius", lambda: px(self.ref(data, btn["radius"])))
            self.btn_phone = take("button shape", "phone.btn.radius", lambda: px(self.ref(data, phone_btn.get("radius", btn["radius"]))))
            # An icon button takes btn.icon-radius: a circle when it is a pill, else that corner on a square.
            self.icon_desktop = take(None, "", lambda: px(self.ref(data, btn.get("icon-radius", "999"))), 999.0)
            self.icon_phone = take(None, "", lambda: px(self.ref(data, phone_btn.get("icon-radius", btn.get("icon-radius", "999")))), 999.0)
            if None in (self.btn_desktop, self.btn_phone):
                self.btn_desktop = self.btn_phone = None
        self.shadow_tokens = take("shadow", "shadow.light and shadow.dark",
                                  lambda: {mode: {k: v for k, v in data["shadow"][mode].items()} for mode in ("light", "dark")})
        # Each shadow is CSS text the check can read (an object or a list in its place skips the rule).
        if self.shadow_tokens and take("shadow", "shadows it can read", lambda: [parse_shadow(v) for mode in self.shadow_tokens.values()
                                                                                  for v in mode.values()]) is None:
            self.shadow_tokens = None
        self.focus_width = take(None, "", lambda: px(data["focus"]["width"]))
        self.group_pad = take("group inset", "group.pad", lambda: px(self.ref(data, data["group"]["pad"])))
        found = re.search(r"up to (\d+)px", str(phone.get("$note", "")))
        self.phone_max = float(found.group(1)) if found else 640.0
        self.colors = colors
        self.phone_colors = {mode: {**colors[mode], **phone_colors[mode]} for mode in colors} if colors else None
        # Alpha forms the look itself defines: its own translucent tokens and shadow colours, and the
        # color-mix(..., N%, transparent) mixes components.css draws (the tab bar, progress tracks, hovers).
        alphas = {round(c[3], 3) for t in (colors or {}, phone_colors) for mode in t.values() for c in mode.values() if 0 < c[3] < 1}
        for mode in (self.shadow_tokens or {}).values():
            for value in mode.values():
                alphas |= {round(c[3], 3) for _, _, c in parse_shadow(value) if c and 0 < c[3] < 1}
        components = read_text(design / "components.css")
        alphas |= {round(float(p) / 100, 3) for p in re.findall(r"color-mix\(in srgb,\s*(?:var\([^()]*\)|[\w-]+)\s+([\d.]+)%,\s*transparent\)", components)}
        self.alphas = sorted(alphas)
        # Line heights components.css writes as numbers (buttons 1.1, fields 1.3, tabs and chips 1.2, avatars 1).
        if leading is not None:
            leading |= {float(n) for n in re.findall(r"line-height:\s*([\d.]+)\s*[;}]", components)}
        self.leading = sorted(leading) if leading is not None else None
        self.radius_pct = sorted({float(n) for n in re.findall(r"border-radius:\s*([\d.]+)%", components)})
        self.shadows = {mode: self.mode_shadows(mode, components) for mode in ("light", "dark")} if self.shadow_tokens else None

    @staticmethod
    def ref(data, value):
        m = re.fullmatch(r"\{([\w.-]+)\}", str(value))
        if not m:
            return value
        node = data
        for key in m.group(1).split("."):
            node = node[key]
        return node

    def palette(self, mode, width):
        """The colours allowed in a mode at a width: the phone's replace the look's own up to the phone width."""
        if not self.colors:
            return None
        return self.phone_colors[mode] if width <= self.phone_max else self.colors[mode]

    def mode_shadows(self, mode, components):
        """Each allowed shadow as parsed layers: the tokens, and the inset underline components.css draws."""
        allowed = {f"--shadow-{k}": parse_shadow(v) for k, v in self.shadow_tokens[mode].items()}
        for decl in re.findall(r"box-shadow:\s*([^;}]+)", components):
            if "var(--" not in decl or re.fullmatch(r"\s*var\(--[\w-]+\)\s*", decl):
                continue
            text = decl
            if self.focus_width is not None:
                text = re.sub(r"calc\(\s*-1\s*\*\s*var\(--focus-width\)\s*\)", f"-{self.focus_width}px", text)
            # Volt marks the current row with inset var(--space-1) 0 0 var(--color-accent).
            text = re.sub(r"var\(--space-([\w-]+)\)", lambda m: f"{self.space_named[m.group(1)]:g}px" if m.group(1) in self.space_named
                          else m.group(0), text)
            text = re.sub(r"var\(--color-([\w-]+)\)", lambda m: hexof(self.colors[mode][m.group(1)]) if self.colors and
                          m.group(1) in self.colors[mode] else m.group(0), text)
            if "var(" not in text:
                allowed[decl.strip()] = parse_shadow(text)
        return allowed


def read_text(path):
    try:
        return path.read_text()
    except OSError:
        return ""


# ---------- Chromium over the DevTools pipe ----------

def find_chromium(given):
    """Playwright's headless shell: full Chrome in its new headless mode does not deliver the request
    interception that keeps the page off the network, so it is not used unless named."""
    if sys.platform.startswith(("win", "cygwin", "msys")):
        raise NotChecked("Windows: the checker hands Chromium a pipe that only macOS and Linux can open")
    if given or os.environ.get("CLARITY_CHROMIUM"):
        path = given or os.environ["CLARITY_CHROMIUM"]
        if not (os.path.isfile(path) and os.access(path, os.X_OK)):
            raise NotChecked(f"no Chromium at {path}")
        # A full browser app can put a keychain or first-run prompt on the screen; the headless shell cannot.
        if os.path.basename(path) not in ("chrome-headless-shell", "headless_shell"):
            raise NotChecked(f"not a headless shell, so not started: {path}")
        return path
    roots = [os.environ.get("PLAYWRIGHT_BROWSERS_PATH", ""), os.path.expanduser("~/Library/Caches/ms-playwright"),
             os.path.expanduser("~/.cache/ms-playwright")]
    found = []
    for root in filter(None, roots):
        for pattern in ("chromium_headless_shell-*/*/chrome-headless-shell", "chromium_headless_shell-*/*/headless_shell"):
            for path in glob.glob(os.path.join(root, pattern)):
                build = re.search(r"chromium_headless_shell-(\d+)/", path)
                if os.access(path, os.X_OK):
                    found.append((int(build.group(1)) if build else 0, path))
    if found:
        return max(found)[1]
    for name in ("chrome-headless-shell", "headless_shell"):
        path = shutil.which(name)
        if path:
            return path
    raise NotChecked("no Chromium: install Playwright's headless shell (npx playwright install chromium) or set CLARITY_CHROMIUM")


def local_path(url):
    """The file a file: URL names, as written (links not followed)."""
    return urllib.request.url2pathname(urllib.parse.urlparse(url).path)


def inside(path, roots):
    """True when path, its links followed, lies in one of the roots."""
    real = os.path.realpath(path)
    return any(os.path.commonpath([real, root]) == root for root in roots)


LIVE = []  # browsers running, for the TERM handler


def stopped(signum, frame):
    """run-role's time limit sends TERM: end Chromium, say so and exit 2, not checked."""
    for browser in list(LIVE):
        try:
            os.killpg(browser.proc.pid, signal.SIGKILL)
        except OSError:
            pass
        shutil.rmtree(browser.profile, ignore_errors=True)
    os.write(1, b"render-check: FAIL (not checked) stopped by its time limit before it finished\n")
    os._exit(2)


class Browser:
    def __init__(self, path, sandbox=True):
        # Only these folders may be read: the mockup's own, or the preview page's for the look reference.
        self.roots = []
        self.sandbox = sandbox
        self.profile = tempfile.mkdtemp(prefix="render-check.")
        r1, w1 = os.pipe()
        r2, w2 = os.pipe()

        def fds():  # the DevTools pipe is the child's fd 3 (commands in) and fd 4 (replies out)
            a, b = os.dup(r1), os.dup(w2)
            os.dup2(a, 3)
            os.dup2(b, 4)

        args = [path, "--headless", "--remote-debugging-pipe", f"--user-data-dir={self.profile}", "--no-first-run",
                "--no-default-browser-check", "--use-mock-keychain", "--password-store=basic", "--disable-background-networking",
                "--disable-component-update", "--disable-sync", "--disable-extensions", "--hide-scrollbars", "--mute-audio", "--force-color-profile=srgb",
                "--host-resolver-rules=MAP * ~NOTFOUND", "--proxy-server=http://127.0.0.1:9",
                # WebRTC would send UDP past the proxy: allow it none.
                "--force-webrtc-ip-handling-policy=disable_non_proxied_udp", "--webrtc-ip-handling-policy=disable_non_proxied_udp",
                "about:blank"]
        if not sandbox:
            args.insert(1, "--no-sandbox")  # only after the sandbox would not start (main says so in the report)
        try:
            self.proc = subprocess.Popen(args, pass_fds=(3, 4), preexec_fn=fds, stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, start_new_session=True)
        except OSError as error:
            raise NotChecked(f"Chromium would not start: {error}")
        LIVE.append(self)
        os.close(r1)
        os.close(w2)
        self.out = os.fdopen(w1, "wb", buffering=0)
        self.inp = os.fdopen(r2, "rb", buffering=0)
        self.lock, self.cond = threading.Lock(), threading.Condition()
        self.replies, self.events, self.next_id, self.closed = {}, [], 0, False
        threading.Thread(target=self.read, daemon=True).start()
        try:
            self.call("Browser.getVersion", timeout=30)
        except RenderError as error:
            self.close()
            raise NotChecked(f"Chromium would not start: {error}")

    def read(self):
        buf = b""
        while True:
            try:
                chunk = self.inp.read(1 << 16)
            except OSError:
                chunk = b""
            if not chunk:
                with self.cond:
                    self.closed = True
                    self.cond.notify_all()
                return
            buf += chunk
            while b"\0" in buf:
                raw, buf = buf.split(b"\0", 1)
                msg = json.loads(raw)
                if msg.get("method") == "Fetch.requestPaused":
                    try:
                        self.paused(msg)
                    except RenderError:
                        pass  # the browser is going; the waiting call reports it
                with self.cond:
                    if "id" in msg:
                        self.replies[msg["id"]] = msg
                    else:
                        self.events.append(msg)
                    self.cond.notify_all()

    def paused(self, msg):
        """Let data:, blob:, about: and file: in the allowed folders through; refuse every other request."""
        p = msg["params"]
        url = p["request"]["url"]
        if url.startswith(OUTSIDE_OK) and (not url.startswith("file:") or inside(local_path(url), self.roots)):
            self.send("Fetch.continueRequest", {"requestId": p["requestId"]}, msg.get("sessionId"))
        else:
            self.send("Fetch.failRequest", {"requestId": p["requestId"], "errorReason": "BlockedByClient"}, msg.get("sessionId"))

    def send(self, method, params=None, session=None):
        with self.lock:
            self.next_id += 1
            msg = {"id": self.next_id, "method": method, "params": params or {}}
            if session:
                msg["sessionId"] = session
            try:
                self.out.write(json.dumps(msg).encode() + b"\0")
            except OSError as error:
                raise RenderError(f"Chromium closed the pipe: {error}")
            return self.next_id

    def call(self, method, params=None, session=None, timeout=60):
        key = self.send(method, params, session)
        end = time.time() + timeout
        with self.cond:
            while key not in self.replies:
                if self.closed:
                    raise RenderError(f"Chromium exited during {method}")
                if not self.cond.wait(max(0.0, end - time.time())) and time.time() >= end:
                    raise RenderError(f"{method} timed out after {timeout}s")
            reply = self.replies.pop(key)
        if "error" in reply:
            raise RenderError(f"{method}: {reply['error'].get('message')}")
        return reply.get("result", {})

    def wait_event(self, name, session, timeout):
        end = time.time() + timeout
        with self.cond:
            while not any(e.get("method") == name and e.get("sessionId") == session for e in self.events):
                if self.closed:
                    raise RenderError(f"Chromium exited before {name}")
                if not self.cond.wait(max(0.0, end - time.time())) and time.time() >= end:
                    raise RenderError(f"the page did not finish loading in {timeout}s")

    def close(self):
        try:
            os.killpg(self.proc.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        shutil.rmtree(self.profile, ignore_errors=True)
        if self in LIVE:
            LIVE.remove(self)


COLLECT = Path(__file__).with_name("render_collect.js")


def shot_folder(folder):
    """A folder of screenshots, whose old PNGs the check removes, must lie inside the working folder (the project), and
    no folder between the two may be a link: through one, the removal would reach files elsewhere."""
    root = os.path.realpath(os.getcwd())
    real = os.path.realpath(folder)
    if real == root or os.path.commonpath([root, real]) != root:
        raise NotChecked(f"refusing to write screenshots in {folder}: it is not inside the working folder")
    at = Path.cwd() / folder
    while os.path.realpath(at) != root:
        if at.is_symlink():
            raise NotChecked(f"refusing to write screenshots in {folder}: {os.path.relpath(at)} is a link")
        if at.parent == at:
            raise NotChecked(f"refusing to write screenshots in {folder}: it is not inside the working folder")
        at = at.parent
    return folder


def write_file(folder, name, data):
    """Write one file in folder under a plain name, never through a link that a project could plant there."""
    path = folder / name
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o644)
    except OSError as error:
        if path.is_symlink():
            raise NotChecked(f"refusing to write {path}: it is a link")
        raise NotChecked(f"could not write {path}: {error}")
    with os.fdopen(fd, "wb") as out:
        out.write(data)


def write_png(folder, name, data):
    """Write one PNG from Chromium's base64 data."""
    write_file(folder, name, base64.b64decode(data))


def pin(mode):
    """Script that sets a pinned data-theme on <html> to this render's mode; returns the pinned value, or null."""
    m = json.dumps(mode)
    return ("(() => { const r = document.documentElement, t = r.getAttribute('data-theme'); "
            f"if ((t === 'light' || t === 'dark') && t !== {m}) {{ r.setAttribute('data-theme', {m}); "
            # The switch starts the page's colour transitions; end them, so the colours read are the new mode's.
            "for (const a of document.getAnimations()) if (a instanceof CSSTransition) a.finish(); return t; } return null; })()")


# A section's box; one set to display: contents has none, so the box of what it holds (render_collect.js does the same).
SECTION_BOX = ("((s) => { if (getComputedStyle(s).display !== 'contents') return s.getBoundingClientRect(); "
               "const range = document.createRange(); range.selectNodeContents(s); return range.getBoundingClientRect(); })")
DOCK = ("(() => { for (const el of document.querySelectorAll('body *')) { const cs = getComputedStyle(el); "
        "if (cs.position !== 'sticky' || cs.bottom === 'auto') continue; "
        "for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) { const st = getComputedStyle(a); "
        "if (['hidden', 'auto', 'scroll'].includes(st.overflowY) && a.scrollHeight <= a.clientHeight + 1) "
        "a.style.setProperty('overflow', 'clip', 'important'); } } })()")
# The page's title and each screen's name for the screens page, in document order: the text of the mockup's own
# link to it (the first outside that screen with text), else the screen's first h1-h3, else its id.
NAMES = ("(() => { const clean = (t) => (t || '').replace(/\\s+/g, ' ').trim(), links = [...document.querySelectorAll('a[href]')]; "
         "const names = [...document.querySelectorAll('section[id]')].map((s) => { "
         "const a = links.find((l) => l.getAttribute('href') === '#' + s.id && !s.contains(l) && clean(l.innerText)); "
         "const h = s.querySelector('h1, h2, h3'); return [s.id, (a && clean(a.innerText)) || (h && clean(h.innerText)) || s.id]; }); "
         "return { title: clean(document.title), names }; })()")


def render(browser, url, width, mode, script, fonts, shots, phone=None, screens=None):
    """Load the page once and return what the collector read, the requests it made and its section PNGs. With
    screens, also each section's name and the width and height of each section's PNG, for the screens page."""
    target = browser.call("Target.createTarget", {"url": "about:blank"})["targetId"]
    session = browser.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
    try:
        for method in ("Page.enable", "Network.enable"):
            browser.call(method, {}, session)
        browser.call("Fetch.enable", {"patterns": [{"urlPattern": "*"}]}, session)
        browser.call("Emulation.setScriptExecutionDisabled", {"value": not script}, session)
        browser.call("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": mode},
                                                                 {"name": "prefers-reduced-motion", "value": "reduce"}]}, session)
        browser.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False}, session)
        nav = browser.call("Page.navigate", {"url": url}, session)
        if nav.get("errorText"):
            raise RenderError(f"could not open the mockup: {nav['errorText']}")
        browser.wait_event("Page.loadEventFired", session, 60)
        browser.call("Runtime.evaluate", {"expression": "document.fonts.ready.then(() => 1)", "awaitPromise": True}, session, timeout=30)
        time.sleep(0.3 if script else 0.1)
        # A page that pins its mode on <html> is drawn in this render's mode, so its dark render is checked dark.
        pinned = browser.call("Runtime.evaluate", {"expression": pin(mode), "returnByValue": True}, session)["result"].get("value")
        source = COLLECT.read_text()
        result = browser.call("Runtime.evaluate", {"expression": f"({source})({json.dumps(fonts)})", "returnByValue": True}, session,
                              timeout=120)
        if result.get("exceptionDetails"):
            raise RenderError(f"reading the page failed: {result['exceptionDetails'].get('exception', {}).get('description', '')[:300]}")
        data = result["result"]["value"]
        data["pinned"] = pinned
        if screens is not None:
            data["screens"] = browser.call("Runtime.evaluate", {"expression": NAMES, "returnByValue": True}, session)["result"]["value"]
            data["screens"]["sizes"] = {}
        if shots is not None or screens is not None:
            # After the checks: each section scrolled into a window as tall as it, so sticky bars sit where a
            # person scrolling to it would see them, not where a capture beyond the window leaves them.
            for sec in data["sections"]:
                if sec["w"] < 1 or sec["h"] < 1 or not PLAIN_ID.fullmatch(sec["id"]):
                    continue
                tall = int(min(max(900, sec["h"] + 1), 16000))
                browser.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": tall, "deviceScaleFactor": 1,
                                                                    "mobile": False}, session)
                where = "(() => { const s = document.getElementById(%s), box = " + SECTION_BOX + "; scrollTo(0, box(s).top + scrollY); " \
                        "const r = box(s); return [r.left + scrollX, r.top + scrollY, r.width, r.height]; })()"
                box = browser.call("Runtime.evaluate", {"expression": where % json.dumps(sec["id"]), "returnByValue": True},
                                   session)["result"]["value"]
                shot = browser.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True, "clip": {
                    "x": box[0], "y": box[1], "width": box[2], "height": min(box[3], 16000), "scale": 1}}, session, timeout=120)
                png = base64.b64decode(shot["data"])
                for folder in (shots, screens):
                    if folder is not None:
                        write_file(folder, f"{sec['id']}-{width}.png", png)
                if screens is not None:  # a PNG's width and height sit at bytes 16 to 24 of its header
                    data["screens"]["sizes"][sec["id"]] = (int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big"))
        if phone is not None and width == PHONE[0]:
            # The phone's first screen: each section's top in a window a phone's height, so a bar docked to the
            # bottom of the screen sits where a phone shows it, over the content, not at the section's foot.
            browser.call("Emulation.setDeviceMetricsOverride", {"width": PHONE[0], "height": PHONE[1], "deviceScaleFactor": 1,
                                                                "mobile": False}, session)
            # A mockup draws each screen in a frame that hides its overflow, which would hold a bar stuck to the
            # bottom inside the frame; clip instead, so the bar docks to the screen as the drawn app's would.
            browser.call("Runtime.evaluate", {"expression": DOCK, "returnByValue": True}, session)
            for sec in data["sections"]:
                if sec["w"] < 1 or sec["h"] < 1 or not PLAIN_ID.fullmatch(sec["id"]):
                    continue
                # The screen starts at the section's top; below a caption only when the section draws its screen in a
                # frame: a child that hides its overflow and holds the screen's own top (a header, nav, h1 or h2),
                # after nothing a person could tap. A screen drawn as several blocks keeps its top blocks.
                first = "(() => { const s = document.getElementById(%s), box = " + SECTION_BOX + ", b = box(s); let top = b.top; " \
                        "const tap = 'a[href], button, input, select, textarea, summary, [role=button], [role=link], [tabindex]'; " \
                        "for (const k of s.children) { const cs = getComputedStyle(k); " \
                        "if (cs.overflowX !== 'visible' || cs.overflowY !== 'visible') { " \
                        "if (k.querySelector('header, nav, h1, h2, [role=banner]')) top = k.getBoundingClientRect().top; break; } " \
                        "if (k.matches(tap) || k.querySelector(tap)) break; } scrollTo(0, top + scrollY); " \
                        "const r = box(s), t = top - b.top + r.top; " \
                        "return [r.left + scrollX, t + scrollY, r.width, Math.min(r.bottom - t, innerHeight - Math.max(t, 0))]; })()"
                box = browser.call("Runtime.evaluate", {"expression": first % json.dumps(sec["id"]), "returnByValue": True},
                                   session)["result"]["value"]
                if box[3] < 1:
                    continue
                shot = browser.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False, "clip": {
                    "x": box[0], "y": box[1], "width": box[2], "height": box[3], "scale": 1}}, session, timeout=120)
                write_png(phone, f"{sec['id']}-{width}-first.png", shot["data"])
        with browser.cond:
            events = [e for e in browser.events if e.get("sessionId") == session]
            browser.events = [e for e in browser.events if e.get("sessionId") != session]
        return data, events
    finally:
        try:
            browser.call("Target.closeTarget", {"targetId": target}, timeout=15)
        except RenderError:
            pass


LOOK_TILE = {390: 1560, 1280: 1200}  # one screen height per reference PNG, so an image viewer keeps the detail
LOOK_TILES = 3


def look_reference(browser, look, preview, out):
    """Capture the look's own panel of the preview page (section#look-<slug>), light, script off, at 390 and 1280,
    in tiles of one screen height, at most LOOK_TILES per width. A look the preview does not show gets none."""
    for old in out.glob("look-*.png"):
        old.unlink()
    if not look.slug or not preview.is_file():
        return []
    saved = []
    for width in WIDTHS:
        target = browser.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        session = browser.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        try:
            browser.call("Page.enable", {}, session)
            browser.call("Fetch.enable", {"patterns": [{"urlPattern": "*"}]}, session)
            browser.call("Emulation.setScriptExecutionDisabled", {"value": True}, session)
            browser.call("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": "light"},
                                                                     {"name": "prefers-reduced-motion", "value": "reduce"}]}, session)
            browser.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False}, session)
            browser.call("Page.navigate", {"url": preview.resolve().as_uri()}, session)
            browser.wait_event("Page.loadEventFired", session, 60)
            show = ("(() => { const want = document.getElementById(%s); if (!want) return null; "
                    "for (const p of document.querySelectorAll('[role=tabpanel]')) p.hidden = p !== want; "
                    "want.hidden = false; const r = want.getBoundingClientRect(); "
                    "return [r.left + scrollX, r.top + scrollY, r.width, r.height]; })()") % json.dumps("look-" + look.slug)
            box = browser.call("Runtime.evaluate", {"expression": show, "returnByValue": True}, session)["result"].get("value")
            if not box or box[2] < 1 or box[3] < 1:
                return saved
            tile = LOOK_TILE[width]
            browser.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": tile, "deviceScaleFactor": 1, "mobile": False}, session)
            for n in range(min(LOOK_TILES, int(-(-box[3] // tile)))):
                top = box[1] + n * tile
                shot = browser.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True, "clip": {
                    "x": box[0], "y": top, "width": box[2], "height": min(tile, box[1] + box[3] - top), "scale": 1}}, session, timeout=120)
                name = f"look-{width}-{n + 1}.png"
                write_png(out, name, shot["data"])
                saved.append(name)
        finally:
            try:
                browser.call("Target.closeTarget", {"targetId": target}, timeout=15)
            except RenderError:
                pass
    return saved


# ---------- Screens page ----------

# The page the founder opens at the PRD stop: light only, no script, nothing from the network. Each picture is a
# link to its PNG, for full size.
SCREENS_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root{color-scheme:light}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#f2f2f7;color:#1c1c1e;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;overflow-x:clip}
header,section{max-width:1240px;margin:0 auto;padding:0 16px}
header{padding-top:28px}
h1{font-size:34px;line-height:1.1;margin:0 0 8px}
h2{font-size:28px;line-height:1.15;margin:0}
p{margin:0 0 12px;max-width:44em}
.muted{color:#6c6c70}
nav{position:sticky;top:0;z-index:2;background:rgba(242,242,247,.94);backdrop-filter:blur(8px);border-bottom:1px solid #d1d1d6}
nav div{max-width:1240px;margin:0 auto;padding:8px 16px;display:flex;flex-wrap:wrap;gap:8px}
nav a{display:inline-flex;align-items:center;min-height:40px;padding:0 16px;border-radius:999px;background:#fff;color:#0060c8;font-weight:600;text-decoration:none;border:1px solid #d1d1d6}
a:focus-visible{outline:3px solid #0070eb;outline-offset:2px}
section{padding-top:32px;padding-bottom:24px;scroll-margin-top:60px}
.head{margin-bottom:20px}
figure{margin:0}
figcaption{font-weight:600;margin:0 0 8px}
.wins{display:grid;gap:36px}
.frame{background:#fff;border:1px solid #c7c7cc;border-radius:10px;overflow:hidden;box-shadow:0 8px 30px rgba(0,0,0,.08)}
.bar{display:flex;gap:7px;align-items:center;height:30px;padding:0 12px;background:#e9e9ed;border-bottom:1px solid #d1d1d6}
.bar i{width:10px;height:10px;border-radius:50%;background:#c7c7cc}
.page{display:block;padding:3.2% 0;cursor:zoom-in}
.page img{display:block;margin:0 auto;height:auto}
.tels{display:grid;gap:28px 24px;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));align-items:start}
.tel .body{display:block;border:9px solid #1c1c1e;border-radius:36px;overflow:hidden;background:#fff;max-width:390px;cursor:zoom-in}
.tel img{display:block;width:100%;height:auto}
</style>
</head>
<body>
<header>
  <h1>__TITLE__</h1>
  <p class="muted">__COUNT__ of the mockup, each twice: first in a desktop browser 1280 pixels wide, then on a phone 390 pixels wide. Tap a picture to see it at full size. The pictures show light mode.</p>
</header>
<nav aria-label="Sections"><div>
  <a href="#browser">In a browser</a>
  <a href="#phone">On a phone</a>
  <a href="__MOCKUP__">Open the mockup</a>
</div></nav>
<section id="browser">
  <div class="head"><h2>How it looks in a browser</h2><p class="muted">A window 1280 pixels wide, shrunk to fit your screen.</p></div>
  <div class="wins">
__BROWSER__
  </div>
</section>
<section id="phone">
  <div class="head"><h2>How it looks on a phone</h2><p class="muted">A screen 390 pixels wide, like an iPhone. Each picture is the whole screen, top to bottom, as you would see it by scrolling.</p></div>
  <div class="tels">
__PHONE__
  </div>
</section>
</body>
</html>
"""


def screens_page(folder, mockup, title, names, sizes):
    """Write folder/index.html: every screen with a picture, in the mockup's order, in a browser window at 1280 and
    in a phone outline at 390. A desktop picture's width is its share of 1280, so a narrower screen stays to scale."""
    e = html.escape
    order, seen = [], set()
    for sid, name in names:
        if sid not in seen and any(sid in sizes[w] for w in WIDTHS):
            seen.add(sid)
            order.append((sid, name))
    browser = "\n".join(
        f'<figure class="win"><figcaption>{e(name)}</figcaption><div class="frame"><div class="bar"><i></i><i></i><i></i></div>'
        f'<a class="page" href="{e(sid)}-1280.png" aria-label="Open {e(name)} in a browser at full size">'
        f'<img src="{e(sid)}-1280.png" width="{w}" height="{h}" style="width:{min(w / 12.8, 100):.2f}%" loading="lazy" '
        f'alt="{e(name)}, in a desktop browser"></a></div></figure>'
        for sid, name in order if sid in sizes[1280] for w, h in [sizes[1280][sid]])
    phone = "\n".join(
        f'<figure class="tel"><figcaption>{e(name)}</figcaption><a class="body" href="{e(sid)}-390.png" '
        f'aria-label="Open {e(name)} on a phone at full size"><img src="{e(sid)}-390.png" width="{w}" height="{h}" loading="lazy" '
        f'alt="{e(name)}, on a phone"></a></figure>'
        for sid, name in order if sid in sizes[390] for w, h in [sizes[390][sid]])
    none = "<p>No screen to show: the mockup draws no section with an id.</p>"
    link = urllib.parse.quote(os.path.relpath(os.path.realpath(mockup), os.path.realpath(folder)).replace(os.sep, "/"))
    fill = {"TITLE": e(f"{title}, every screen" if title else "Every screen of the mockup"),
            "COUNT": f"The {len(order)} screen{'' if len(order) == 1 else 's'}", "MOCKUP": e(link),
            "BROWSER": browser or none, "PHONE": phone or none}
    # One pass, so a name that happens to read __PHONE__ stays a name.
    page = re.sub(r"__([A-Z]+)__", lambda m: fill[m.group(1)], SCREENS_PAGE)
    write_file(folder, "index.html", page.encode())


# ---------- Checks ----------

def blend(top, alpha, under):
    return tuple(top[i] * alpha + under[i] * (1 - alpha) for i in range(3)) + (1.0,)


def luminance(c):
    def lin(v):
        v = max(0.0, min(255.0, v)) / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return int((la + 0.05) / (lb + 0.05) * 100) / 100  # rounded down, as tokens.json rounds


class Checker:
    def __init__(self, look):
        self.look = look
        self.failures, self.notes, self.spacing = {}, [], {}

    def fail(self, rule, label, el, prop, value, allowed):
        key = (rule, el["sel"], prop, value, allowed)
        entry = self.failures.setdefault(key, dict(rule=rule, selector=el["sel"], text=el.get("text", ""), property=prop,
                                                   value=value, allowed=allowed, renders=[], count=0))
        if label not in entry["renders"]:
            entry["renders"].append(label)
        entry["count"] = max(entry["count"], 1)

    def color_ok(self, c, palette):
        if c is None:
            return False
        if c[3] <= 0.001:
            return True
        for token in palette.values():
            if all(abs(c[i] - token[i]) <= 1.01 for i in range(3)):
                if abs(c[3] - token[3]) <= 0.011:
                    return True
                if token[3] >= 0.999 and any(abs(c[3] - a) <= 0.011 for a in self.look.alphas):
                    return True
        return False

    def nearest(self, c, mode, palette, phone):
        best = min(palette.items(), key=lambda kv: sum((c[i] - kv[1][i]) ** 2 for i in range(3)))
        where = f"color.{mode}" + (f" with phone.color.{mode}" if phone else "")
        return f"a look {mode} colour (nearest: {best[0]} {hexof(best[1])}; the {len(palette)} in tokens.json {where})"

    def check_render(self, label, width, mode, data, events, design_dir):
        look = self.look
        mode = data.get("theme") or mode  # a pinned data-theme was switched to this mode before reading
        els = data["elements"]
        palette, phone = look.palette(mode, width), width <= look.phone_max
        # Colours
        for el in els:
            if not el["vis"] or palette is None:
                continue
            for prop, value in el["colors"]:
                c = parse_color(value)
                if not self.color_ok(c, palette):
                    self.fail("colour", label, el, prop, hexof(c) if c else value,
                              self.nearest(c, mode, palette, phone) if c else f"a look {mode} colour")
            if el.get("nativeAccent") == "auto":
                self.fail("colour", label, el, "accent-color", "auto (the browser's own colour)", f"a look {mode} colour")
        # Type
        stacks = data["fonts"]
        sizes = look.phone_sizes if phone else look.sizes  # tokens.css sets the phone's own text sizes below its width
        for el in els:
            if not (el["vis"] and el["text_bearing"]):
                continue
            if look.fonts is not None and el["fontFamily"] not in stacks.values():
                self.fail("font", label, el, "font-family", el["fontFamily"], "the look's stack: " + stacks.get("text", ""))
            fs = el["fontSize"]
            on_scale = sizes is None or any(abs(fs - s) <= 0.05 for s in sizes) or (look.hero and look.hero[0] - 0.05 <= fs <= look.hero[1] + 0.05)
            if not on_scale:
                allowed = ", ".join(f"{s:g}px" for s in sizes) + (f", or {look.hero[0]:g}-{look.hero[1]:g}px for the hero number" if look.hero else "")
                self.fail("type size", label, el, "font-size", f"{fs:g}px", allowed)
            lh = el["lineHeight"]
            if el["pseudo"] == "placeholder" or el["svg"] or look.leading is None:
                continue  # a placeholder sits in its field's line; SVG text has no line height
            # Clarity's own .toast-action and .tabs-item are buttons left at the browser's "normal": allowed on controls.
            ok = (lh is None and el["tag"] in ("button", "input", "select", "textarea")) or lh is not None and any(abs(lh - r * fs) <= 0.51 for r in look.leading)
            if not ok:
                found = "normal (the browser's default)" if lh is None else f"{lh:g}px ({lh / fs:.3g} x {fs:g}px)"
                self.fail("line height", label, el, "line-height", found, ", ".join(f"{r:g}" for r in look.leading) + " times the font size")
        # Corners
        allowed_r = ", ".join(f"{r:g}px" for r in look.radii or []) + "".join(f", {p:g}%" for p in look.radius_pct)
        for el in els:
            if not el["vis"]:
                continue
            for corner in el["radius"] if look.radii is not None else []:
                for part in corner.split():
                    ok = (part.endswith("%") and any(abs(float(part[:-1]) - p) < 0.01 for p in look.radius_pct)) or \
                         (part.endswith("px") and any(abs(float(part[:-2]) - r) < 0.01 for r in look.radii))
                    if not ok:
                        self.fail("radius", label, el, "border-radius", corner, allowed_r)
                        break
            if el["btn"] and not el["pseudo"] and look.btn_desktop is not None:
                self.check_button(label, width, el)
            elif el["iconOnly"] and not circle(el):
                self.notes.append(f"{label}: {el['sel']} is an icon-only button but not .btn-icon and not a circle")
        # Shadows
        for el in els:
            if not el["vis"] or el["boxShadow"] == "none" or look.shadows is None:
                continue
            got = parse_shadow(el["boxShadow"])
            if not any(same_shadow(got, want) for want in look.shadows[mode].values()):
                self.fail("shadow", label, el, "box-shadow", el["boxShadow"],
                          "none or " + ", ".join(k for k in look.shadows[mode]) + f" ({mode})")
        for group in data["groups"]:
            for side in ("left", "right"):
                if not group[side] or self.look.group_pad is None:
                    continue  # nothing drawn in the group, or no group.pad to hold it to
                gap, sel, text = group[side]
                if gap >= self.look.group_pad - 0.5:
                    continue
                self.fail("group inset", label, {"sel": sel, "text": text}, f"distance from {group['sel']}'s {side} edge",
                          f"{gap:g}px", f"at least {self.look.group_pad:g}px (tokens.json group.pad)")
        self.check_contrast(label, data, mode)
        self.check_requests(label, events, data, design_dir)
        self.check_spacing(data)
        self.check_targets(label, width, data)
        self.check_hidden(label, data)
        self.check_overflow(label, width, data)
        self.check_tells(label, data)
        if data["frames"]:
            self.fail("unchecked", label, {"sel": ", ".join(data["frames"][:3]), "text": ""}, "frame",
                      f"{len(data['frames'])} iframe, frame, object or embed", "none: their content cannot be checked")

    def check_button(self, label, width, el):
        w, h = el["w"], el["h"]
        radii = corner_px(el)
        capsule = all(r >= min(w, h) / 2 - 0.5 for r in radii)
        if el["icon"]:
            # btn.icon-radius: a circle when it is a pill (Clarity), else that corner on a square (Steel's 6px on a
            # desktop). On a desktop a drawn phone screen may use the phone's shape.
            look = self.look
            wants = [look.icon_phone] if width <= look.phone_max else [look.icon_desktop, look.icon_phone]
            shaped = abs(w - h) <= 1 and any((capsule if want >= min(w, h) / 2 - 0.5 else all(abs(r - want) < 0.01 for r in radii))
                                             for want in wants)
            if not shaped:
                self.fail("button shape", label, el, "border-radius", f"{' '.join(el['radius'])} on {w:g}x{h:g}px",
                          " or ".join(dict.fromkeys("a circle: as wide as tall, radius at least half" if want >= min(w, h) / 2 - 0.5
                                                    else f"a square with {want:g}px corners (btn.icon-radius)" for want in wants)))
        elif width >= 1000:
            # A drawn phone screen: the page set Clarity's phone radius on a frame no wider than a phone, as
            # tokens.css sets it on the root below the phone width. Its buttons are capsules, as on a phone.
            scope = el.get("scope") or {}
            drawn_phone = (not scope.get("root", True) and scope.get("w", 1e9) <= self.look.phone_max + 0.5 and
                           scope.get("value", "").endswith("px") and abs(px(scope["value"]) - self.look.btn_phone) < 0.01)
            if drawn_phone:
                if not capsule:
                    self.fail("button shape", label, el, "border-radius", f"{' '.join(el['radius'])} on {w:g}x{h:g}px",
                              f"a capsule in the phone frame {scope['sel']} ({self.look.btn_phone:g}px, phone.btn.radius)")
            elif any(abs(r - self.look.btn_desktop) > 0.01 for r in radii):
                where = f"; --btn-radius {scope['value']} set on {scope['sel']}, {scope['w']:g}px wide" if scope and not scope.get("root", True) else ""
                self.fail("button shape", label, el, "border-radius", " ".join(el["radius"]) + where,
                          f"{self.look.btn_desktop:g}px at {width} wide (tokens.json btn.radius), or a capsule inside a drawn phone frame "
                          f"no wider than {self.look.phone_max:g}px that sets --btn-radius to phone.btn.radius")
        elif not capsule:
            self.fail("button shape", label, el, "border-radius", f"{' '.join(el['radius'])} on {w:g}x{h:g}px",
                      f"a capsule at {width} wide ({self.look.btn_phone:g}px, phone.btn.radius)")

    def check_contrast(self, label, data, mode):
        els = data["elements"]
        canvas = (18.0, 18.0, 18.0, 1.0) if data["scheme"] == "dark" else (255.0, 255.0, 255.0, 1.0)
        memo = {}

        def under(i):
            """The colour drawn behind element i's content: canvas, then every background from the root down."""
            if i in memo:
                return memo[i]
            el = els[i]
            base = canvas if el["parent"] < 0 else under(el["parent"])[0]
            image = el["parent"] >= 0 and under(el["parent"])[1]
            bg = parse_color(el["bg"]) or (0.0, 0.0, 0.0, 0.0)
            alpha = bg[3] * el["opacity"]
            color = blend(bg, alpha, base) if alpha > 0 else base
            if el["bgImage"]:
                image = True
            elif alpha >= 0.999:
                image = False
            memo[i] = (color, image)
            return memo[i]

        sys.setrecursionlimit(max(10000, len(els) * 4))
        for i, el in enumerate(els):
            if not el["vis"] or el["disabled"] or el["w"] <= 2 or el["h"] <= 2:
                continue
            if el["text_bearing"] and el["color"]:
                fg = parse_color(el["color"])
                if fg and fg[3] > 0.001:
                    back, image = under(i)
                    drawn = blend(fg, fg[3] * el["opacity"], back)
                    large = el["fontSize"] >= 24 or (el["fontSize"] >= 18.66 and el["fontWeight"] >= 700)
                    need = 3.0 if large else 4.5
                    ratio = contrast(drawn, back)
                    if image:
                        self.notes.append(f"{label}: contrast of {el['sel']} not measured: a background image is behind it")
                    elif ratio < need:
                        self.fail("contrast", label, el, "color on background",
                                  f"{ratio:.2f}:1 ({hexof(drawn)} on {hexof(back)})", f"at least {need:g}:1" + (" (large text)" if large else ""))
            if el["control"]:
                outside = under(el["parent"])[0] if el["parent"] >= 0 else canvas
                own = under(i)[0]
                if contrast(own, outside) >= 3:
                    continue
                best, seen = 0.0, ""
                for color, width in el["borders"]:
                    c = parse_color(color)
                    if c and width >= 1:
                        r = contrast(blend(c, c[3] * el["opacity"], outside), outside)
                        if r >= best:
                            best, seen = r, f"{hexof(c)} on {hexof(outside)}"
                if best < 3:
                    self.fail("contrast", label, el, "control edge", f"{best:.2f}:1 ({seen or 'no border'})",
                              "at least 3:1 for the field's edge or fill against what is around it")

    def check_requests(self, label, events, data, design_dir):
        urls, done, failed = {}, set(), set()
        for e in events:
            p = e.get("params", {})
            if e["method"] == "Network.requestWillBeSent":
                urls[p["requestId"]] = p["request"]["url"]
            elif e["method"] == "Network.loadingFinished":
                done.add(p["requestId"])
            elif e["method"] == "Network.loadingFailed":
                failed.add(p["requestId"])
            elif e["method"] == "Network.webSocketCreated":
                urls["ws:" + p["requestId"]] = p["url"]
        home = str(design_dir.parent)
        for url in sorted(set(urls.values())):
            if not url.startswith(OUTSIDE_OK):
                self.fail("outside request", label, {"sel": "page", "text": ""}, "request", url[:200], "file: only (nothing from another site)")
            elif url.startswith("file:") and not inside(local_path(url), [os.path.realpath(home)]):
                self.fail("outside request", label, {"sel": "page", "text": ""}, "request", os.path.relpath(local_path(url), home)[:200],
                          "a file in the mockup's own folder")
        sheets = set(data["sheets"])
        for name in ("tokens.css", "components.css"):
            url = (design_dir / name).resolve().as_uri()
            loaded = any(u == url and rid in done and rid not in failed for rid, u in urls.items()) and url in sheets
            if not loaded:
                self.fail("design files", label, {"sel": "page", "text": ""}, "stylesheet", f"design/{name} not loaded",
                          f"<link rel=\"stylesheet\" href=\"design/{name}\"> loading {url}")

    def check_targets(self, label, width, data):
        """At phone width every link, button and field is at least 44px each way, with 8px between targets.
        A link inside a sentence is exempt, as WCAG 2.5.8 exempts it."""
        if width > self.look.phone_max:
            return
        size, gap = TARGET, TARGET_GAP
        targets = [t for t in data["targets"] if not t["inline"]]
        for t in targets:
            if t["w"] < size - 0.5 or t["h"] < size - 0.5:
                self.fail("touch target", label, t, "size", f"{t['w']:g}x{t['h']:g}px", f"at least {size:g}x{size:g}px at {width} wide")
        for i, a in enumerate(targets):
            for b in targets[i + 1:]:
                d = side_gap(a, b)
                if d is not None and d < gap - 0.5:
                    self.fail("touch target", label, a, f"distance to {b['sel']}" + (f' "{b["text"]}"' if b["text"] else ""),
                              f"{d:g}px", f"at least {gap:g}px between targets at {width} wide")

    def check_hidden(self, label, data):
        """A link, button or field whose middle lies under something else drawn on top (a docked bar over a sheet's
        buttons) cannot be seen or tapped there. The page behind a dialog or an open menu is covered on purpose."""
        for t in data["hidden"]:
            self.fail("hidden target", label, t, "drawn under", t["cover"], "nothing drawn over the middle of a link, button or field")

    def check_sections(self, label, data):
        """Without script every screen and state shows: each section[id] is drawn, and at least one exists."""
        if not any(sec.get("shown") for sec in data["sections"]):
            self.fail("hidden section", label, {"sel": "page"}, "section[id]", "no section[id] is drawn",
                      "each screen and state in its own section[id], all shown without script (guides/prd.md)")
        for sec in data["sections"]:
            if not sec.get("shown"):
                self.fail("hidden section", label, {"sel": f"section#{sec['id']}"}, "drawn", "hidden or empty",
                          "shown without script; only script may filter sections, as a role switch")

    def check_overflow(self, label, width, data):
        if data["wide"] > width + 1:
            self.fail("overflow", label, {"sel": "page", "text": ""}, "page width", f"{data['wide']:g}px",
                      f"no wider than the {width}px window: nothing scrolls sideways")
        for o in data["overflow"]:
            self.fail("overflow", label, o, o["kind"], o["value"], o["allowed"])

    def check_tells(self, label, data):
        """Generic tells the look's own parts never draw: an emoji as an icon, a decorative gradient, a blur."""
        for el in data["elements"]:
            if not el["vis"]:
                continue
            if el["emoji"]:
                self.fail("emoji icon", label, el, "text", el["emoji"], "an inline-SVG icon, not an emoji")
            for g in el["gradients"]:
                colors = []
                for c in (parse_color(x) for x in g["colors"]):
                    if c and c[3] > 0.001 and not any(all(abs(c[i] - d[i]) <= 2 for i in range(3)) for d in colors):
                        colors.append(c)
                # The look's own gradients draw one colour against transparent (a select's caret, a progress segment).
                if g["kind"] != "linear" or len(colors) >= 2:
                    self.fail("gradient", label, el, "background-image", g["value"][:160],
                              "no decorative gradient: at most one colour against transparent, as the look's own parts draw")
            if el["blur"]:
                self.fail("gradient", label, el, "filter", el["blur"], "no blur on page content (a translucent bar uses backdrop-filter)")

    def check_spacing(self, data):
        for el in data["elements"]:
            if not el["vis"]:
                continue
            for prop, value in el["spacing"]:
                if not any(abs(abs(value) - s) <= 0.01 for s in self.look.spaces):
                    kind = "margin" if prop.startswith("margin") else "padding or gap"
                    entry = self.spacing.setdefault(kind, {}).setdefault(f"{value:g}px", [0, el["sel"]])
                    entry[0] += 1


TARGET, TARGET_GAP = 44.0, 8.0


def side_gap(a, b):
    """The space between two targets side by side in one row; None for targets in different rows, stacked rows
    (a list's rows meet at a hairline by design) and a target drawn inside or over another."""
    if min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]) <= 0:
        return None
    d = max(b["x"] - (a["x"] + a["w"]), a["x"] - (b["x"] + b["w"]))
    return d if d >= 0 else None


def corner_px(el):
    out = []
    for corner in el["radius"]:
        part = corner.split()[0]
        out.append(float(part[:-1]) / 100 * min(el["w"], el["h"]) if part.endswith("%") else float(part[:-2]))
    return out


def circle(el):
    return abs(el["w"] - el["h"]) <= 1 and all(r >= min(el["w"], el["h"]) / 2 - 0.5 for r in corner_px(el))


def same_shadow(got, want):
    if len(got) != len(want):
        return False
    for (gi, gn, gc), (wi, wn, wc) in zip(got, want):
        if gi != wi or any(abs(a - b) > 0.51 for a, b in zip(gn, wn)):
            return False
        if (gc is None) != (wc is None) or (gc and (any(abs(gc[i] - wc[i]) > 1.01 for i in range(3)) or abs(gc[3] - wc[3]) > 0.011)):
            return False
    return True


# ---------- Report ----------

def private(text):
    """The reports stay in the project's .pod/: its own paths relative to it, any other path in a home folder as ~."""
    for root, short in ((os.getcwd(), ""), (os.path.realpath(os.getcwd()), ""),
                        (os.path.expanduser("~"), "~" + os.sep), (os.path.realpath(os.path.expanduser("~")), "~" + os.sep)):
        if len(root) > 1:
            text = text.replace(root.rstrip(os.sep) + os.sep, short)
    return text


def private_data(value):
    """private() on every string of a report's data, before JSON writes a non-ASCII letter in a path as a \\u escape."""
    if isinstance(value, str):
        return private(value)
    if isinstance(value, dict):
        return {private_data(k): private_data(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [private_data(v) for v in value]
    return value


def report(mockup, checker, sections, renders_done, error=None, not_checked=False):
    lines = []
    rules = ["colour", "font", "type size", "line height", "radius", "button shape", "group inset", "shadow", "contrast",
             "touch target", "hidden target", "overflow", "emoji icon", "gradient", "pinned theme", "section id", "hidden section", "outside request",
             "design files", "unchecked"]
    failures = list(checker.failures.values()) if checker else []
    if error:
        verdict = "FAIL (not checked)" if not_checked else "FAIL"
        lines.append(f"render-check: {verdict} {mockup}: {error}")
    else:
        verdict = "FAIL" if failures else "PASS"
        lines.append(f"render-check: {verdict} {mockup}: {len(failures)} failures; {len(sections)} sections; renders: {', '.join(renders_done)}")
        skipped = checker.look.skipped if checker else {}
        for rule in rules:
            found = [f for f in failures if f["rule"] == rule]
            lines.append(f"  {rule}: {'FAIL ' + str(len(found)) if found else 'not checked' if rule in skipped else 'pass'}")
        for rule in rules:
            found = [f for f in failures if f["rule"] == rule]
            for f in found[:25]:
                text = f' "{f["text"]}"' if f["text"] else ""
                lines.append(f"FAIL {rule}: {f['selector']}{text}: {f['property']} {f['value']}; allowed {f['allowed']} [{', '.join(f['renders'])}]")
            if len(found) > 25:
                lines.append(f"FAIL {rule}: and {len(found) - 25} more in the JSON report")
        for kind, values in sorted(checker.spacing.items()):
            top = sorted(values.items(), key=lambda kv: -kv[1][0])
            listed = "; ".join(f"{v} x{n} (e.g. {sel})" for v, (n, sel) in top[:8])
            lines.append(f"spacing, reported not failed: {sum(n for n, _ in values.values())} {kind} values off the 4/8 scale: {listed}")
    # Notes follow a render error too: one says the page was rendered without Chromium's sandbox, and leads.
    for note in sorted(set(checker.notes if checker else []), key=lambda n: (not n.startswith("rendered without"), n))[:10]:
        lines.append(f"note: {note}")
    return verdict, "\n".join(lines)


def main():
    signal.signal(signal.SIGTERM, stopped)
    args = sys.argv[1:]
    opts = {"--json": None, "--shots": None, "--phone-shots": None, "--screens": None, "--chromium": None, "--look-shots": None,
            "--preview": None}
    positional = []
    while args:
        a = args.pop(0)
        if a in opts and args:
            opts[a] = args.pop(0)
        else:
            positional.append(a)
    if len(positional) != 1 or bool(opts["--look-shots"]) != bool(opts["--preview"]):
        print("\n".join(__doc__.strip().splitlines()[2:4]), file=sys.stderr)
        sys.exit(2)
    mockup = Path(positional[0]).resolve()
    checker, sections, renders_done, error, not_checked, browser = None, [], [], None, False, None
    shots = Path(opts["--shots"]) if opts["--shots"] else None
    look_shots = Path(opts["--look-shots"]) if opts["--look-shots"] else None
    phone = Path(opts["--phone-shots"]) if opts["--phone-shots"] else None
    screens = Path(opts["--screens"]) if opts["--screens"] else None
    screen_data = {}  # width: the light, script-off render's names and PNG sizes, for the screens page
    try:
        if not mockup.is_file():
            raise RenderError(f"no mockup at {mockup}")
        look = Look(mockup.parent / "design")
        checker = Checker(look)
        for rule, need in look.skipped.items():
            checker.notes.append(f"{rule}: tokens.json has no {need}, so not checked")
        for folder in (shots, look_shots, phone, screens):
            if folder:
                shot_folder(folder)
        if screens and screens.is_dir():
            # Before anything can fail: a page from an earlier run never outlives one that could not render.
            for old in [*screens.glob("*.png"), screens / "index.html"]:
                if old.is_symlink() or old.is_file():
                    old.unlink()
        chromium = find_chromium(opts["--chromium"])
        try:
            browser = Browser(chromium)
        except NotChecked as first:
            # Linux refuses Chromium's sandbox as root and where user namespaces are blocked (Ubuntu 24.04).
            if not sys.platform.startswith("linux"):
                raise
            browser = Browser(chromium, sandbox=False)
            checker.notes.append(f"rendered without Chromium's sandbox, which would not start here ({first}); "
                                 "the page could still read only its own folder and reach no network")
        browser.roots = [os.path.realpath(mockup.parent)]
        for folder in (shots, look_shots, phone, screens):
            if folder:
                folder.mkdir(parents=True, exist_ok=True)
        if phone:
            for old in phone.glob("*-first.png"):
                old.unlink()
        if shots:  # a screen the mockup no longer has leaves no picture behind
            for old in shots.glob("*.png"):
                old.unlink()
        for width, mode, script in RENDERS:
            label = f"{width} {mode}" + (" script on" if script else "")
            light = mode == "light" and not script
            data, events = render(browser, mockup.as_uri(), width, mode, script, look.fonts or {},
                                  shots if light else None, phone if light else None, screens if light else None)
            if not data["elements"]:
                raise RenderError(f"{label}: the page drew nothing")
            if screens and light:
                screen_data[width] = data["screens"]
                if set(screen_data) == set(WIDTHS):  # both widths' pictures are in: the page, pass or FAIL
                    wide = screen_data[max(WIDTHS)]  # names as a desktop shows them
                    screens_page(screens, mockup, wide["title"], wide["names"], {w: screen_data[w]["sizes"] for w in WIDTHS})
            sections = data["sections"] if not sections else sections
            checker.check_render(label, width, mode, data, events, mockup.parent / "design")
            if not script:
                checker.check_sections(label, data)
            if data.get("pinned"):
                checker.fail("pinned theme", label, {"sel": "html"}, "data-theme", data["pinned"],
                             "none: follow the device's light or dark setting, with both modes working")
            renders_done.append(label)
        for sec in sections:
            if not PLAIN_ID.fullmatch(sec["id"]):
                checker.fail("section id", "page", {"sel": "section"}, "id", sec["id"],
                             "a plain name for its screenshots: letters, digits, - and _, at most 100")
        if look_shots:
            browser.roots = [os.path.realpath(Path(opts["--preview"]).parent)]
            saved = look_reference(browser, look, Path(opts["--preview"]), look_shots)
            checker.notes.append(f"look reference: {', '.join(saved)}" if saved else
                                 f"look reference: none; the preview page shows no look named {look.slug or '(no meta.slug)'}")
    except NotChecked as e:
        error, not_checked = str(e), True
    except RenderError as e:
        error = str(e)
    except Exception as e:  # a fault in this checker is never a pass
        error, not_checked = f"checker fault: {e!r}", True
    finally:
        if browser:
            browser.close()
    verdict, text = report(positional[0], checker, sections, renders_done, error, not_checked)
    print(private(text))
    if opts["--json"]:
        Path(opts["--json"]).write_text(json.dumps(private_data(dict(
            mockup=positional[0], verdict=verdict, error=error, renders=renders_done, sandbox=browser.sandbox if browser else None,
            sections=[s["id"] for s in sections],
            failures=list(checker.failures.values()) if checker else [],
            spacing=checker.spacing if checker else {}, notes=sorted(set(checker.notes)) if checker else [])), indent=1))
    sys.exit(0 if verdict == "PASS" else 2 if not_checked else 1)


if __name__ == "__main__":
    main()
