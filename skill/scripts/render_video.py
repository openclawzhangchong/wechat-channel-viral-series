#!/usr/bin/env python3
"""Render a 9:16 MP4 from a standalone episode HTML by frame-stepping the CSS
animations through the Chrome DevTools Protocol and encoding frames with ffmpeg."""
import argparse
import base64
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.request

import websocket

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
DEFAULT_FFMPEG = (
    r"C:\Users\Administrator\AppData\Local\Microsoft\WinGet\Packages"
    r"\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe"
)


def find_browser(explicit):
    if explicit and pathlib.Path(explicit).exists():
        return explicit
    for p in [
        DEFAULT_EDGE,
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]:
        if pathlib.Path(p).exists():
            return p
    raise FileNotFoundError("No Edge/Chrome binary found; pass --browser")


def find_ffmpeg(explicit):
    if explicit and pathlib.Path(explicit).exists():
        return explicit
    from shutil import which
    found = which("ffmpeg")
    if found:
        return found
    if pathlib.Path(DEFAULT_FFMPEG).exists():
        return DEFAULT_FFMPEG
    raise FileNotFoundError("ffmpeg not found; pass --ffmpeg")


def free_port():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class CDP:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=30,
                                              suppress_origin=True)
        self.msg_id = 0

    def call(self, method, params=None):
        self.msg_id += 1
        mid = self.msg_id
        self.ws.send(json.dumps({"id": mid, "method": method,
                                 "params": params or {}}))
        while True:
            data = json.loads(self.ws.recv())
            if data.get("id") == mid:
                if "error" in data:
                    raise RuntimeError(str(data["error"]))
                return data.get("result", {})

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def wait_for_ws(port, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{port}/json", timeout=2
            ) as r:
                targets = json.load(r)
            pages = [t for t in targets if t.get("type") == "page"]
            if pages:
                return pages[0]["webSocketDebuggerUrl"]
        except Exception:
            pass
        time.sleep(0.3)
    raise TimeoutError("CDP endpoint did not become ready")


def evaluate(cdp, expression):
    res = cdp.call("Runtime.evaluate", {
        "expression": expression,
        "returnByValue": True,
        "awaitPromise": True,
    })
    if "exceptionDetails" in res:
        raise RuntimeError(str(res["exceptionDetails"]))
    return res.get("result", {}).get("value")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--html", required=True, help="standalone episode HTML")
    ap.add_argument("--output", required=True, help="output MP4 path")
    ap.add_argument("--duration", type=float, default=None,
                    help="video duration in seconds; default reads from config")
    ap.add_argument("--fps", type=int, default=12, help="frame rate")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--browser", default=None)
    ap.add_argument("--ffmpeg", default=None)
    args = ap.parse_args()

    html_path = pathlib.Path(args.html).resolve()
    if not html_path.exists():
        print("html not found: " + str(html_path), file=sys.stderr)
        return 1

    # Duration: prefer the total the page computed and exposed on <body data-total>.
    duration = args.duration
    raw = html_path.read_text(encoding="utf-8")
    if duration is None:
        import re
        m = re.search(r'data-total="([0-9.]+)"', raw)
        if m:
            try:
                duration = float(m.group(1))
            except Exception:
                pass
    if duration is None:
        start = raw.find('<script type="application/json" id="episodeData">')
        if start >= 0:
            start = raw.find('>', start) + 1
            end = raw.find('</script>', start)
            try:
                cfg = json.loads(raw[start:end])
                alerts = cfg.get("alerts") or []
                duration = 3.5 + len(alerts) * 6 + 6
                if cfg.get("verdict"):
                    duration += 8
            except Exception:
                pass
    if not duration:
        duration = 27.5

    browser = find_browser(args.browser)
    ffmpeg = find_ffmpeg(args.ffmpeg)

    port = free_port()
    profile = tempfile.mkdtemp(prefix="wb-video-")
    proc = subprocess.Popen([
        browser,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        "--remote-debugging-port=" + str(port),
        "--user-data-dir=" + profile,
        "--window-size=" + str(args.width) + "," + str(args.height),
        "--force-device-scale-factor=1",
        "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    frames_dir = None
    cdp = None
    try:
        ws_url = wait_for_ws(port)
        cdp = CDP(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": args.width, "height": args.height,
            "deviceScaleFactor": 1, "mobile": False,
        })
        cdp.call("Page.navigate", {"url": html_path.as_uri()})
        time.sleep(1.5)

        # Freeze every animation so we can seek deterministically.
        evaluate(cdp, """
          window.__wbFreeze = function(t) {
            document.getAnimations().forEach(function(a) {
              try { a.pause(); a.currentTime = t * 1000; } catch (e) {}
            });
          };
          true;
        """)

        frames_dir = pathlib.Path(tempfile.mkdtemp(prefix="wb-frames-"))
        total_frames = int(round(duration * args.fps))
        for i in range(total_frames):
            t = i / args.fps
            evaluate(cdp, "window.__wbFreeze(%f); true" % t)
            # Allow a paint after seeking.
            time.sleep(0.012)
            shot = cdp.call("Page.captureScreenshot", {
                "format": "png",
                "fromSurface": True,
                "captureBeyondViewport": False,
            })
            data = shot.get("data")
            if not data:
                raise RuntimeError("screenshot failed at frame " + str(i))
            (frames_dir / ("f%05d.png" % i)).write_bytes(
                base64.b64decode(data))

        out = pathlib.Path(args.output).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", str(args.fps),
            "-i", str(frames_dir / "f%05d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-preset", "medium", "-crf", "18",
            "-movflags", "+faststart",
            "-an",
            str(out),
        ]
        subprocess.run(cmd, check=True)
        print(str(out))
        return 0
    except Exception as exc:
        print("render failed: " + str(exc), file=sys.stderr)
        return 1
    finally:
        if cdp:
            cdp.close()
        try:
            proc.terminate()
            proc.wait(timeout=10)
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
