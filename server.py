#!/usr/bin/env python3
"""Sleep Collector clickable prototype. Stdlib server: serves index.html, /run replays typed nights
through the real engine (no JS port, so outputs are identical by construction).
Usage: server.py [port]  |  server.py --check (headless 390px shot + parity on the 6 check nights)"""
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import engine
from collection import BOOK

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        name = self.path.split("?")[0].lstrip("/")
        if name not in ("manifest.webmanifest", "sw.js", "icon-192.png", "icon-512.png"): name = "index.html"  # PWA files, else the page
        ct = {"webmanifest": "application/manifest+json", "js": "text/javascript", "png": "image/png"}.get(name.rsplit(".", 1)[1], "text/html")
        body = open(os.path.join(HERE, name), "rb").read()
        self.send_response(200); self.send_header("Content-Type", ct); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        raw = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        st, rw = engine.run([engine.make_night(n["date"], n["bed"], n["wake"]) for n in raw])
        body = json.dumps({"state": st, "rewards": rw, "book": BOOK}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)

CHECK = [("2026-02-01", "22:30", "06:30"), ("2026-02-02", "22:30", "06:30"), ("2026-02-03", "22:30", "06:30"),
         ("2026-02-04", "22:30", "06:30"), ("2026-02-07", "22:30", "06:30"), ("2026-02-08", "03:00", "06:00")]

def check():
    import threading
    from playwright.sync_api import sync_playwright
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    want_st, want_rw = engine.run([engine.make_night(*c) for c in CHECK])
    st_dust = []; _s = engine.new_state()
    for c in CHECK: engine.apply_night(_s, engine.make_night(*c)); st_dust.append(_s["dust"])
    out = os.path.join(HERE, "shot_390.png")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 800})
        pg.goto(f"http://127.0.0.1:{srv.server_port}/")
        for i, (d, bed, wake) in enumerate(CHECK):
            pg.fill("#date", d); pg.fill("#bed", bed); pg.fill("#wake", wake)
            pg.click("#go")
            w = want_rw[i]
            pg.wait_for_function("t=>document.getElementById('score').textContent+'|'+document.getElementById('dust').textContent===t",
                                 arg=f'{w["score"]:g}|{st_dust[i]}')  # JS prints 100 not 100.0
            assert pg.inner_text("#creature") == (w["creature"] or "none"), (i, w)
        s = want_st
        assert pg.inner_text("#streak") == str(s["streak"]) and pg.inner_text("#best") == str(s["best_streak"])
        assert pg.inner_text("#dust") == str(s["dust"])
        assert pg.evaluate("document.documentElement.scrollWidth") <= 390, "horizontal overflow at 390"
        pg.screenshot(path=out); b.close()
    srv.shutdown()
    print(f"OK 6 nights UI==engine (score, streak, creature, dust), 390px shot {out}")

if __name__ == "__main__":
    if "--check" in sys.argv: check()
    else: HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), H).serve_forever()
