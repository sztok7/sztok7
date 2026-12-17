"""Measure where every link (and every non-link comment line) renders, and write gen/links.json.

The build cuts link tiles from these boxes, so they have to come from a real browser. Run this
whenever the page changes; the build refuses to run on stale boxes.

usage (repo root): python3 tools/measure_links.py
"""
import base64
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from gen.page import LINKS_FILE, WIDTH, html_digest, render_html  # noqa: E402

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PORT = 9345

JS = """(() => {
  const page = document.querySelector('.p').getBoundingClientRect();
  const box = el => { const r = el.getBoundingClientRect();
    return [r.left - page.left, r.top - page.top, r.right - page.left, r.bottom - page.top]
      .map(v => Math.round(v * 100) / 100); };
  const links = {};
  for (const el of document.querySelectorAll('[data-link]')) links[el.dataset.link] = box(el);
  const lines = [];
  for (const l of document.querySelectorAll('.cbody .l'))
    for (const n of l.childNodes)
      if (n.nodeType === 3 && n.textContent.trim()) {
        const range = document.createRange(); range.selectNodeContents(n); lines.push(box(range));
      }
  return {links, lines};
})()"""


def _ws(url):
    hostport, path = url[5:].split("/", 1)
    host, port = hostport.split(":")
    s = socket.create_connection((host, int(port)))
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall((f"GET /{path} HTTP/1.1\r\nHost: {hostport}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        buf += s.recv(4096)
    return s


def _send(s, obj):
    data = json.dumps(obj).encode()
    head = bytearray([0x81])
    n = len(data)
    if n < 126:
        head.append(0x80 | n)
    else:
        head.append(0x80 | 126)
        head += struct.pack(">H", n)
    mask = os.urandom(4)
    s.sendall(bytes(head) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))


def _exact(s, n):
    out = b""
    while len(out) < n:
        out += s.recv(n - len(out))
    return out


def _recv(s):
    msg = b""
    while True:
        b1, b2 = _exact(s, 2)
        n = b2 & 0x7F
        if n == 126:
            n = struct.unpack(">H", _exact(s, 2))[0]
        elif n == 127:
            n = struct.unpack(">Q", _exact(s, 8))[0]
        msg += _exact(s, n)
        if b1 & 0x80:
            return json.loads(msg)


def measure(content: dict) -> dict:
    html, height = render_html(content, "light")
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(
            '<!DOCTYPE html><html><body style="margin:0">'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}">'
            f'<foreignObject x="0" y="0" width="{WIDTH}" height="{height}">{html}</foreignObject></svg>'
            "</body></html>", encoding="utf-8")
        chrome = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", f"--remote-debugging-port={PORT}",
                                   f"--user-data-dir={tmp}/profile", "about:blank"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version")
                    break
                except OSError:
                    time.sleep(0.2)
            req = urllib.request.Request(f"http://127.0.0.1:{PORT}/json/new?file://{page}", method="PUT")
            target = json.loads(urllib.request.urlopen(req).read())
            s = _ws(target["webSocketDebuggerUrl"])
            time.sleep(1.5)  # let fonts and the avatar settle
            _send(s, {"id": 1, "method": "Runtime.evaluate",
                      "params": {"expression": JS, "returnByValue": True}})
            while True:
                m = _recv(s)
                if m.get("id") == 1:
                    return m["result"]["result"]["value"]
        finally:
            chrome.terminate()
            chrome.wait()


def main():
    content = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
    boxes = measure(content)
    boxes["digest"] = html_digest(content)
    LINKS_FILE.write_text(json.dumps(boxes, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{LINKS_FILE.relative_to(ROOT)}: {len(boxes['links'])} links, {len(boxes['lines'])} text lines")


if __name__ == "__main__":
    main()
