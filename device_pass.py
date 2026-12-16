#!/usr/bin/env python3
"""Device compatibility pass (scoped): layout holds 320-1024px wide, no horizontal overflow.
Shoots store/screenshots/device_<width>.png at each width and asserts scrollWidth <= viewport width.
Usage: device_pass.py --check"""
import os, sys, threading
from http.server import HTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from server import H

WIDTHS = [320, 390, 768, 1024]
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "store", "screenshots")

def check():
    from playwright.sync_api import sync_playwright
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.makedirs(OUT_DIR, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w in WIDTHS:
            pg = b.new_page(viewport={"width": w, "height": 900})
            pg.goto(f"http://127.0.0.1:{srv.server_port}/")
            pg.fill("#bed", "22:30"); pg.fill("#wake", "06:30"); pg.click("#go")
            pg.wait_for_function("document.getElementById('score').textContent!=='-'")
            scroll_w = pg.evaluate("document.documentElement.scrollWidth")
            assert scroll_w <= w, f"horizontal overflow at {w}px: scrollWidth={scroll_w}"
            pg.screenshot(path=os.path.join(OUT_DIR, f"device_{w}.png"))
            pg.close()
        b.close()
    srv.shutdown()
    print(f"OK layout holds 320-1024px, no overflow, shots in {OUT_DIR}")

if __name__ == "__main__":
    if "--check" in sys.argv: check()
    else: print(__doc__)
