"""Capture the application's own pages as figures for Chapter III.

WHY THIS IS A SCRIPT AND NOT A SET OF MANUAL SCREENSHOTS
--------------------------------------------------------
A screenshot pasted into a thesis is a claim about what the software does,
and it stops being true the moment the interface changes. The nine analysis
figures are regenerated from the result files for exactly that reason, and
the interface figures are held to the same standard: this script signs in to
the running application, fetches the pages it documents, and renders them.
Re-running it after an interface change produces figures that agree with the
software, rather than figures that used to.

HOW IT WORKS
------------
Sign in over HTTP with the operator's own credentials, keeping the session
cookie, and then stand up a one-request-at-a-time reverse proxy in front of
the application that attaches that cookie to everything passing through it.
Headless Edge -- the same rasteriser `figures_png` uses for the SVGs -- is
pointed at the proxy and photographs the result.

The proxy is the part worth explaining. An earlier version of this script
fetched each page's markup and rendered that markup from a file, which fails
in a way that is easy to miss: the pages fill their tables from the API after
they load, those requests carry no session when the page is a local file, and
the application correctly refuses them. The dashboard that came out of it
showed "Failed to fetch" in red and an empty models table directly beneath a
tile reporting ten model versions -- a figure that contradicted itself on the
same screen. Rendering through a proxy means the browser is making the same
requests a signed-in operator's browser makes, so the figure is the page
rather than a partial reconstruction of it.

Two details are deliberate. The render runs at a device scale factor of 2, so
a page laid out at 1440 CSS pixels is captured at 2880, which is about 460
dots per inch across the thesis text column; interface text is small, and a
screenshot that is soft on the page reads as carelessness. And the capture
window is taller than any of these pages, with the unused remainder trimmed
afterwards, because a window sized to guess at the page height either cuts
content off or leaves a band of empty background beneath it.

CREDENTIALS
-----------
Prompted for and never echoed, exactly as `scripts/manage_users.py` does it.
Nothing is written to disk but the images.

Usage:
    python docs/make_app_screens.py                  # all pages
    python docs/make_app_screens.py --user admin
"""
from __future__ import annotations

import argparse
import getpass
import http.cookiejar
import http.server
import json
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figures_png                                          # noqa: E402

OUT_DIR = Path("figures/screens")

# Laid out at a desktop width and captured at twice that, which is what makes
# the interface type legible once the image is scaled to the text column.
CSS_WIDTH = 1440
CSS_HEIGHT = 1500
SCALE = 2

# The pages the thesis documents, in the order Chapter III introduces them.
# `auth` is False for the sign-in page, which is by definition what an
# unauthenticated visitor sees.
#
# Each carries its own capture height, because these pages do not all want
# the same one. The sign-in page centres its card in whatever height it is
# given, so a tall window photographs a small form adrift in a field of
# background; the content pages want a window tall enough not to cut them
# off, with the remainder trimmed.
PAGES = [
    ("app-login", "/login", False, 820),
    ("app-dashboard", "/", True, 1800),
    ("app-reports", "/reports", True, 1500),
    # The same page with a run on it. `autorun=1` is read by the proxy, not
    # by the application: it marks the one response that gets the script
    # below appended to it. The figure that results is the application's own
    # rendering of a real inference, not a mock-up of one.
    ("app-result", "/reports?autorun=1", True, 2300),
    ("app-settings", "/settings", True, 1700),
]

# Driving the page rather than reconstructing its output. A screenshot of an
# empty Results panel documents the request and not the answer, and the
# answer -- the segmentation, the measurements, and the exposure and finding
# lines that §3-4-2 and §3-4-4 are about -- is the part of this application a
# reader most needs to see. The page is therefore asked to do what an
# operator would do: choose a volume, choose the model, and submit.
AUTORUN = """
<script>
window.addEventListener('load', function () {
  // A synthetic volume from sample_data/, never a cohort one. This figure
  // is published in the thesis and the repository, and the slice viewer
  // renders the B-scan itself: a Duke or Noor volume here would put real
  // patient imaging into both. volume_003 is used because it carries fluid
  // on nine of its sixteen slices, so the finding and measurement lines
  // Fig. 3-7 is about have something to report. main.js prefers this field
  // over the dropdown, so the dropdown is left alone.
  var named = document.getElementById('predict-volume-name');
  if (named) {
    named.value = 'volume_003';
  } else {
    var volume = document.getElementById('predict-volume');
    var choices = Array.prototype.slice.call(volume.options)
        .filter(function (o) { return o.value; });
    if (!choices.length) { return; }
    volume.value = choices[0].value;
  }

  var model = document.getElementById('predict-model');
  Array.prototype.forEach.call(model.options, function (o) {
    if (o.value === 'duke_demo') { model.value = o.value; }
  });

  // The PDF is written to disk and never appears on this page, so asking
  // for one would only add seconds to the capture.
  document.getElementById('predict-report').checked = false;
  document.getElementById('predict-form')
      .dispatchEvent(new Event('submit', { cancelable: true }));
});
</script>
"""


def sign_in(base: str, username: str, password: str) -> str:
    """Sign in, and return the session cookie as a request header value."""
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    form = urllib.parse.urlencode({"username": username,
                                   "password": password,
                                   "next": "/"}).encode()
    try:
        with opener.open(f"{base}/login", form, timeout=30) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise SystemExit("Incorrect username or password.")
        raise
    # A 401 is caught above; a 200 here means the login page came back with
    # its error banner rather than the redirect, which is the same failure.
    if "Incorrect username or password" in body:
        raise SystemExit("Incorrect username or password.")
    # Any cookie at all: the application names its session cookie in one
    # place and this script should not be a second place that has to agree
    # with it. Naming it here was wrong once already -- the cookie is
    # `oct_session`, not `session`, so a successful sign-in was reported as
    # a failure.
    if not list(jar):
        raise SystemExit("Signed in, but the server set no cookie.")
    return "; ".join(f"{c.name}={c.value}" for c in jar)


def warm_inference(base: str, cookies: str) -> None:
    """Run once through the API before the page is asked to run it.

    Loading a checkpoint is the slow part of a first inference, and the
    application keeps it loaded afterwards. Doing it here means the capture
    photographs a finished result rather than a spinner, and it also fails
    loudly here -- where the message is readable -- rather than silently
    producing a figure of an error state.
    """
    request = urllib.request.Request(f"{base}/reports")
    request.add_header("Cookie", cookies)
    with urllib.request.urlopen(request, timeout=60) as response:
        page = response.read().decode("utf-8", "replace")

    block = page.split('id="predict-volume"', 1)[-1].split("</select>", 1)[0]
    volumes = [(value, text) for value, text in
               re.findall(r'<option value="([^"]+)"[^>]*>([^<]*)</option>', block)
               if value]
    if not volumes:
        print("  no uploaded volume to run on; the result figure will be "
              "of an empty panel")
        return
    duke = [v for v in volumes if "subject" in v[1].lower()]
    volume_id = (duke or volumes)[0][0]

    body = json.dumps({"volume_id": volume_id, "model_name": "duke_demo",
                       "version": "promoted",
                       "generate_report": False}).encode()
    request = urllib.request.Request(f"{base}/predict", data=body,
                                     method="POST")
    request.add_header("Cookie", cookies)
    request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            result = json.loads(response.read())
        print(f"  warmed: {volume_id} through duke_demo, "
              f"{len(result.get('slices') or [])} slice(s)")
    except urllib.error.HTTPError as exc:
        print(f"  warm-up refused ({exc.code}): {exc.read()[:200]!r}")


def signed_in_proxy(base: str, cookies: str):
    """A local proxy onto the application that is already signed in.

    Everything the browser asks for is passed through with the session
    cookie attached, so the pages and the API calls they make after loading
    are answered as they would be for a signed-in operator.
    """
    upstream = base

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def log_message(self, *_args):            # keep the console readable
            pass

        def _pass_through(self, body: bytes | None) -> None:
            request = urllib.request.Request(
                upstream + self.path, data=body, method=self.command)
            request.add_header("Cookie", cookies)
            for header in ("Content-Type", "Accept", "X-Requested-With"):
                if header in self.headers:
                    request.add_header(header, self.headers[header])
            try:
                response = urllib.request.urlopen(request, timeout=60)
                status, payload = response.status, response.read()
                headers = response.headers
            except urllib.error.HTTPError as exc:
                status, payload, headers = exc.code, exc.read(), exc.headers
            except OSError as exc:
                self.send_error(502, str(exc))
                return
            kind = headers.get("Content-Type")
            if ("autorun=1" in self.path and kind
                    and kind.startswith("text/html")
                    and b"</body>" in payload):
                payload = payload.replace(
                    b"</body>", AUTORUN.encode() + b"</body>", 1)
            try:
                self.send_response(status)
                if kind:
                    self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            except OSError:
                # The browser closes connections it no longer needs once the
                # page has what it wants, and the screenshot is taken either
                # way. Letting that surface as a traceback makes a run that
                # worked look like a run that failed.
                pass

        def do_GET(self):
            self._pass_through(None)

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            self._pass_through(self.rfile.read(length) if length else b"")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def shoot(url: str, png: Path, height: int = CSS_HEIGHT) -> None:
    """Render one page to a PNG at twice its layout width."""
    png.unlink(missing_ok=True)
    # A page that runs an inference has to be given time for it. Virtual
    # time in Chromium stops advancing while a fetch is outstanding, so this
    # is a ceiling rather than a wait: an ordinary page is still captured as
    # soon as it goes quiet.
    budget = 180000 if "autorun=1" in url else 8000
    subprocess.run(
        [str(figures_png._edge()), "--headless", "--disable-gpu",
         "--no-sandbox", "--hide-scrollbars",
         f"--force-device-scale-factor={SCALE}",
         f"--screenshot={png.resolve()}",
         f"--window-size={CSS_WIDTH},{height}",
         f"--virtual-time-budget={budget}",
         url],
        check=False, capture_output=True, timeout=600)
    # Edge's launcher returns before the browser has finished writing the
    # file; see the note in figures_png for what that cost the first time.
    figures_png._wait_for(png)


def trim(png: Path, pad: int = 24) -> tuple[int, int]:
    """Drop the empty band beneath a page shorter than the capture window.

    The window has to be taller than the tallest page or content is cut off,
    which leaves the shorter pages sitting above a strip of background. The
    strip is uniform, so it is found by walking up from the bottom while each
    row is still a single colour, and a little padding is kept so the trim
    does not shave the footer.
    """
    from PIL import Image

    with Image.open(png) as image:
        image = image.convert("RGB")
        width, height = image.size
        bottom = height
        while bottom > 1:
            row = image.crop((0, bottom - 1, width, bottom))
            if len(row.getcolors(maxcolors=4) or [None] * 5) != 1:
                break
            bottom -= 1
        bottom = min(height, bottom + pad)
        if bottom < height:
            image = image.crop((0, 0, width, bottom))
        image.save(png)
        return image.size


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", default="http://localhost:8000",
                    help="where the application is running")
    ap.add_argument("--user", default="admin",
                    help="an administrator account; the dashboard's training "
                         "and job cards are not rendered for other roles")
    args = ap.parse_args()
    base = args.base.rstrip("/")

    try:
        urllib.request.urlopen(f"{base}/login", timeout=10).read()
    except OSError as exc:
        raise SystemExit(f"Nothing answering at {base} ({exc}). Start the "
                         f"application first.")

    password = getpass.getpass(f"Password for {args.user}: ")
    cookies = sign_in(base, args.user, password)
    warm_inference(base, cookies)
    server, proxy = signed_in_proxy(base, cookies)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        for name, path, auth, height in PAGES:
            png = OUT_DIR / f"{name}.png"
            # The sign-in page is photographed through the application
            # itself rather than the proxy, because the proxy is signed in
            # and the whole point of that page is what a visitor who is not
            # signed in meets.
            shoot((proxy if auth else base) + path, png, height)
            width, pixels = trim(png)
            print(f"  {png}  {width}x{pixels}")
    finally:
        server.shutdown()
    print(f"\n{len(PAGES)} pages captured into {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
