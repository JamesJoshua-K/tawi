"""Film the real website on a phone-size screen, one frame at a time, in step with the voice.

Run: python film_app.py <address of the site> <timeline.json> <folder>
Nothing here is drawn by hand: each frame is a picture of the website in this repository.
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

FPS = 30
TOUCH = """() => { const d = document.createElement('div'); d.id = 'touch';
  d.style.cssText = 'position:fixed;z-index:99;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(21,25,29,.30);border:2px solid rgba(255,255,255,.9);opacity:0;pointer-events:none';
  document.body.append(d); }"""


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Film:
    def __init__(self, page, folder, start, end):
        self.page, self.folder, self.start, self.frames = page, folder, start, int(round((end - start) * FPS))
        self.actions, self.scrolls = [], []
        os.makedirs(folder, exist_ok=True)

    def at(self, time, action):
        self.actions.append((time, action))

    def scroll(self, time, seconds, target):
        """target: a CSS selector and the distance from the top of the screen."""
        self.scrolls.append([time, seconds, target, None])

    def tap(self, time, selector, action=None):
        def down():
            box = self.page.locator(selector).bounding_box()
            x, y = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5
            self.page.evaluate("([x, y]) => { const d = document.getElementById('touch').style; d.left = x + 'px'; d.top = y + 'px'; d.opacity = 1; d.transform = 'scale(1.25)' }", [x, y])
        self.at(time - 0.30, down)
        self.at(time - 0.10, lambda: self.page.evaluate("() => { document.getElementById('touch').style.transform = 'scale(.8)' }"))
        if action:
            self.at(time, action)
        self.at(time + 0.30, lambda: self.page.evaluate("() => { document.getElementById('touch').style.opacity = 0 }"))

    def run(self):
        page = self.page
        self.actions.sort(key=lambda a: a[0])
        waiting = list(self.actions)
        for f in range(self.frames):
            now = self.start + f / FPS
            while waiting and waiting[0][0] <= now:
                waiting.pop(0)[1]()
            for s in self.scrolls:
                time, seconds, (selector, top), known = s
                if time <= now <= time + seconds + 1 / FPS:
                    if known is None:
                        s[3] = known = page.evaluate("([q, top]) => [scrollY, Math.max(0, scrollY + document.querySelector(q).getBoundingClientRect().top - top)]", [selector, top])
                    page.evaluate("y => scrollTo(0, y)", known[0] + (known[1] - known[0]) * ease((now - time) / seconds))
            page.clock.run_for(33 if f % 3 else 34)
            page.screenshot(path=os.path.join(self.folder, f"{f:04d}.jpg"), type="jpeg", quality=92)
        print(self.folder, self.frames, "frames")


def main(address, timeline, folder):
    with open(timeline, encoding="utf-8") as handle:
        lines = {line["id"]: line for line in json.load(handle)["lines"]}

    def word(line, text, skip=0):
        hits = [w[0] for w in lines[line]["words"] if w[2].strip(".,").lower() == text]
        return hits[skip] if len(hits) > skip else lines[line]["start"]

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_context(viewport={"width": 390, "height": 800}, device_scale_factor=2.4, color_scheme="light", reduced_motion="no-preference").new_page()
        page.clock.install()
        page.goto(f"{address}?lang=en")
        for _ in range(30):
            page.wait_for_timeout(60)
            page.clock.run_for(50)
        page.evaluate(TOUCH)
        pick = lambda sel, value: (lambda: page.select_option(sel, value))
        pick("#place", "ruwais")()
        page.fill("#people", "20")
        pick("#tank", "14")()
        page.clock.run_for(50)

        # 1. Three questions, one answer
        film = Film(page, os.path.join(folder, "demo1"), lines["tawi"]["end"] + 0.1, lines["range"]["end"] + 0.35)
        film.scroll(film.start + 0.1, 0.8, (".panel", 26))
        film.tap(word("ask3", "where") + 0.35, "#place", pick("#place", "liwa"))
        people = word("ask3", "people")
        film.tap(people - 0.1, "#people", lambda: page.fill("#people", "5"))
        film.at(people + 0.22, lambda: page.fill("#people", "50"))
        film.tap(word("ask3", "tank"), "#tank", pick("#tank", "7"))
        film.scroll(lines["ask3"]["end"] - 0.05, 0.85, ("#headline", 34))
        film.at(lines["answer"]["end"] - 0.6, lambda: page.evaluate("() => { document.getElementById('play').click(); if (document.getElementById('play').textContent.startsWith('Play')) document.getElementById('play').click() }"))
        film.scroll(lines["range"]["start"] + 1.2, 1.2, ("#facts", 300))
        film.run()

        # 2. The tank table, Arabic, WhatsApp
        film = Film(page, os.path.join(folder, "demo2"), lines["holds"]["end"] + 0.5, lines["share"]["end"] + 0.5)
        page.evaluate("() => scrollTo(0, scrollY + document.querySelector('#headline').getBoundingClientRect().top - 34)")
        film.scroll(lines["bigger"]["start"] + 0.1, 1.3, ("#options", 150))
        def arabic():
            page.evaluate("() => { document.getElementById('lang').click(); const a = document.querySelector('#headline').getBoundingClientRect().top; scrollTo(0, scrollY + a - 26) }")
        film.at(lines["arabic"]["start"] + 0.25, arabic)
        film.scroll(lines["share"]["start"] - 0.1, 0.6, ("#share", 620))
        film.tap(lines["share"]["start"] + 1.0, "#share")
        film.run()
        page.evaluate("() => { window.open = (u) => { window.sent = decodeURIComponent(u.split('text=')[1]) } }")
        for lang in ("ar", "en"):
            page.evaluate("() => document.getElementById('share').click()")
            with open(os.path.join(folder, f"message_{lang}.txt"), "w", encoding="utf-8") as handle:
                handle.write(page.evaluate("() => window.sent"))
            page.evaluate("() => document.getElementById('lang').click()")
            page.wait_for_timeout(300)
        browser.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
