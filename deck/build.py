"""Join the slides in one page and print them to a PDF.

Run:     python deck/build.py      (needs: pip install playwright, playwright install chromium)
Output:  deck/index.html and deck/tawi-pitch-deck.pdf
"""
import os
import re

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["cover", "outage", "fifteen", "days", "tool", "proof", "next", "try"]


def read(*path):
    with open(os.path.join(HERE, *path), encoding="utf-8") as handle:
        return handle.read()


def main():
    slides = "\n".join(re.sub(r"<aside>.*?</aside>\n?", "", read("slides", name + ".html"), flags=re.S) for name in ORDER)
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Tawi pitch deck</title>
<style>
@font-face {{ font-family: Rubik; font-weight: 400 800; src: url("../site/fonts/rubik-arabic.woff2") format("woff2"); unicode-range: U+0600-06FF, U+0750-077F, U+FB50-FDFF, U+FE70-FEFC; }}
@font-face {{ font-family: Rubik; font-weight: 400 800; src: url("../site/fonts/rubik-latin.woff2") format("woff2"); unicode-range: U+0000-00FF, U+2000-206F; }}
@page {{ size: 1920px 1080px; margin: 0; }}
* {{ box-sizing: border-box; print-color-adjust: exact; -webkit-print-color-adjust: exact; }}
body {{ margin: 0; }}
section {{ position: relative; width: 1920px; height: 1080px; overflow: hidden; break-after: page; }}
section:last-of-type {{ break-after: auto; }}
{read("deck.css")}</style>
</head>
<body>
{slides}
</body>
</html>
"""
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(page)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": 1920, "height": 1080})
        tab.goto("file:///" + os.path.join(HERE, "index.html").replace(os.sep, "/"), wait_until="networkidle")
        tab.evaluate("document.fonts.ready")
        tab.pdf(path=os.path.join(HERE, "tawi-pitch-deck.pdf"), prefer_css_page_size=True, print_background=True)
        browser.close()
    print("deck/tawi-pitch-deck.pdf is ready")


if __name__ == "__main__":
    main()
