"""Make the pictures of the deck from the parts of the video.

Run: python deck/make_images.py <build folder>      (the build folder of video/make_video.py; needs Pillow, Playwright and segno)
Its folder "pics" holds the stills of video/scene/scene.py: deck_cover, deck_crowd, deck_dusk, and deck_day1, 4, 7 and 10.
"""
import base64
import json
import os
import sys

import segno
from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "video"))
import make_video  # noqa: E402

BUILD = sys.argv[1]


def save(image, name):
    image.convert("RGB").save(os.path.join(HERE, "img", name), quality=88)


def frame(shot, number):
    return Image.open(os.path.join(BUILD, "frames", shot, f"{number:04d}.png")).convert("RGB")


def picture(name):
    return Image.open(os.path.join(BUILD, "pics", name + ".png"))


def main():
    for name in ("cover", "crowd", "dusk"):
        save(picture(f"deck_{name}"), name + ".jpg")
    for day in (1, 4, 7, 10):
        save(picture(f"deck_day{day}"), f"day{day}.jpg")
    dark = Image.new("RGB", (1920, 1080), (29, 19, 12))
    save(Image.blend(frame("drain", 0).filter(ImageFilter.GaussianBlur(22)), dark, 0.62), "blur.jpg")
    for name in ("haze", "dune"):
        photo = Image.open(os.path.join(ROOT, "video", "photos", name + ".jpg"))
        photo = photo.resize((1920, round(photo.height * 1920 / photo.width)), Image.LANCZOS)
        top = round((photo.height - 1080) * 0.62)
        save(photo.crop((0, top, 1920, top + 1080)), name + ".jpg")
    with open(os.path.join(ROOT, "video", "script.json"), encoding="utf-8") as handle:
        link = json.load(handle)["link"]
    segno.make("https://" + link + "/", error="m").save(os.path.join(HERE, "img", "qr.svg"), border=2, dark="#1d130c")

    address = make_video.serve(os.path.abspath(BUILD))
    with sync_playwright() as p:
        page = make_video.open_stage(p, address + "?deck", BUILD)
        cuts = page.evaluate("() => window.cuts")
        page.evaluate("t => window.seek(t)", cuts["dusk"] - 0.05)
        data = page.evaluate("() => document.getElementById('proof').toDataURL('image/png')")
        with open(os.path.join(HERE, "img", "proof.png"), "wb") as handle:
            handle.write(base64.b64decode(data.split(",")[1]))
    for source, name in ((("demo1", 260), "phone-en"), (("demo2", 125), "phone-table")):
        save(Image.open(os.path.join(BUILD, "film", source[0], f"{source[1]:04d}.jpg")), name + ".jpg")


if __name__ == "__main__":
    main()
