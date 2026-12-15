"""Make the demo video from its parts: the 3D shots, the film of the app, the photos, the voice and the sound.

Run:    python video/make_video.py <build folder>                 the full video
        python video/make_video.py <build folder> still 12.5 20   pictures at these seconds, to check the look
Output: video/tawi-demo.mp4 and video/tawi-demo.srt

The build folder holds the parts. See "How to make the video again" in video/README.md.
Needs Playwright for Python, numpy and ffmpeg.
"""
import functools
import http.server
import json
import multiprocessing
import os
import subprocess
import sys
import threading
import wave

import numpy as np
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FPS, RATE, WORKERS = 30, 48000, int(os.environ.get("WORKERS", 4))


class Server(http.server.SimpleHTTPRequestHandler):
    build = None

    def translate_path(self, path):
        path = path.split("?")[0]
        base = self.build if path.startswith("/build/") else ROOT
        full = os.path.join(base, *path.removeprefix("/build").strip("/").split("/"))
        if full.endswith(".jpg") and not os.path.exists(full):
            full = full[:-3] + "png"
            while "frames" in full and not os.path.exists(full):  # a preview during the render: use the frame before
                number = int(os.path.basename(full)[:-4])
                if number == 0:
                    full = os.path.join(base, "frames", "drain", "0000.png")  # the shot is not there yet
                    break
                full = os.path.join(os.path.dirname(full), f"{number - 1:04d}.png")
        return full

    def log_message(self, *args):
        pass


def serve(build):
    handler = type("Handler", (Server,), {"build": build})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/video/stage.html"


def open_stage(p, address, build):
    page = p.chromium.launch().new_page(viewport={"width": 1920, "height": 1080})
    page.on("pageerror", lambda e: print("ERROR", e, flush=True))
    counts = {n.upper(): len(os.listdir(os.path.join(build, "film", n))) for n in ("demo1", "demo2")}
    page.add_init_script(f"Object.assign(window, {json.dumps(counts)})")
    page.goto(address)
    page.wait_for_function("() => window.seek")
    return page


def capture(job):
    address, build, times = job
    with sync_playwright() as p:
        page = open_stage(p, address, build)
        for name, t in times:
            if os.environ.get("KEEP") and os.path.exists(name):  # continue a run that stopped
                continue
            page.evaluate("t => window.seek(t)", t)
            page.screenshot(path=name, type="jpeg", quality=96)


def read_wave(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
        data = data.reshape(-1, w.getnchannels()).mean(axis=1)
        n = int(len(data) * RATE / w.getframerate())
        return np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data)


def noise(n, low, high, seed):
    """Noise between two frequencies. Low frequencies are stronger, as in wind."""
    spectrum = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / RATE)
    shape = np.exp(-((np.log(np.maximum(f, 1)) - np.log((low * high) ** 0.5)) / np.log(high / low) * 2) ** 2)
    out = np.fft.irfft(spectrum * shape / np.sqrt(np.maximum(f, 20)), n)
    return out / np.abs(out).max()


def points(n, keys):
    t = np.arange(n) / RATE
    return np.interp(t, [k[0] for k in keys], [k[1] for k in keys])


def drop(size=1.0):
    t = np.arange(int(0.22 * RATE)) / RATE
    pitch = 620 * size + 900 * size * t / 0.22
    return np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * np.exp(-t * 26) * np.minimum(1, t * 900)


def sound(build, cuts, total, path):
    """The voice, quiet wind, soft low notes and a water drop for each key day. All sounds except the voice are calculated here."""
    n = int(total * RATE)
    voice, extra = np.zeros(n), np.zeros(n)
    with open(os.path.join(build, "voice", "timeline.json"), encoding="utf-8") as handle:
        lines = {line["id"]: line for line in json.load(handle)["lines"]}
    for key, line in lines.items():
        data = read_wave(os.path.join(build, "voice", f"{key}.wav"))
        first = int(line["start"] * RATE)
        voice[first:first + len(data)] += data[:n - first]
    voice *= 0.10 / np.sqrt(np.mean(voice[np.abs(voice) > 0.01] ** 2))

    stop = lines["stop"]["end"]
    wind = noise(n, 180, 700, 1) * (0.65 + 0.35 * noise(n, 0.05, 0.3, 2))
    extra += wind * points(n, [(0, 0), (0.8, .075), (cuts["buy"], .05), (stop, .05), (stop + .6, .085), (cuts["grid"], .06), (cuts["tawi"], .03), (cuts["demo"], .012),
                               (cuts["nine"] - .3, .012), (cuts["nine"] + .5, .05), (cuts["demo2"], .012), (cuts["dusk"] - .3, .012), (cuts["dusk"] + 1, .07), (total - 1.5, .07), (total, 0)])
    t = np.arange(n) / RATE
    def chord(notes, keys):
        wave_sum = sum(np.sin(2 * np.pi * f * t + i) * (1 + .3 * np.sin(2 * np.pi * (.07 + .02 * i) * t)) / (1 + i * .5) for i, f in enumerate(notes))
        return wave_sum / len(notes) * points(n, keys)
    d = cuts
    extra += chord([73.42, 110.0, 146.83, 174.61], [(0, 0), (d["drain"], 0), (d["drain"] + 2, .035), (d["why"], .035), (d["tawi"] - .6, .02), (d["tawi"] + .5, 0), (total, 0)])
    extra += chord([87.31, 130.81, 174.61, 220.0, 261.63], [(0, 0), (d["tawi"] - .3, 0), (d["tawi"] + 1.2, .035), (d["demo"] + 1, .018), (d["proof"], .018), (d["dusk"] + 2, .035), (total - 1.8, .035), (total, 0)])
    for moment, size in ((lines["day1"]["start"], 1.0), (lines["day5"]["start"], .9), (lines["day10"]["start"], .75), (cuts["tawi"] + .1, 1.0), (lines["end"]["start"] - .1, 1.0)):
        first, data = int((moment - .12) * RATE), drop(size) * .06
        extra[first:first + len(data)] += data
    extra *= 1.8
    mixed = np.clip(voice + extra, -1, 1)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes((mixed * 32000).astype(np.int16).tobytes())
    print(f"voice {20 * np.log10(np.sqrt(np.mean(voice[np.abs(voice) > .01] ** 2))):.1f} dB, other sounds {20 * np.log10(np.sqrt(np.mean(extra ** 2))):.1f} dB")


def stamp(seconds):
    ms = max(0, round(seconds * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main(build, stills):
    address = serve(os.path.abspath(build))
    with sync_playwright() as p:
        page = open_stage(p, address, build)
        total, cuts, captions = page.evaluate("() => [window.total, window.cuts, window.captions]")
        if stills:
            for t in stills:
                page.evaluate("t => window.seek(t)", float(t))
                page.screenshot(path=os.path.join(build, f"still_{float(t):06.2f}.jpg"), type="jpeg", quality=92)
            return
    folder = os.path.join(build, "out")
    os.makedirs(folder, exist_ok=True)
    frames = [(os.path.join(folder, f"{i:05d}.jpg"), i / FPS) for i in range(int(total * FPS))]
    size = len(frames) // WORKERS + 1
    with multiprocessing.Pool(WORKERS) as pool:
        pool.map(capture, [(address, build, frames[i:i + size]) for i in range(0, len(frames), size)])
    audio = os.path.join(build, "mix.wav")
    sound(build, cuts, total, audio)
    with open(os.path.join(HERE, "tawi-demo.srt"), "w", encoding="utf-8", newline="\n") as handle:
        for i, c in enumerate(captions, 1):
            handle.write(f"{i}\n{stamp(c['from'])} --> {stamp(c['to'])}\n{c['text']}\n\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(folder, "%05d.jpg"), "-i", audio,
                    "-frames:v", str(len(frames)), "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", os.path.join(HERE, "tawi-demo.mp4")], check=True)
    print(f"{total:.1f} seconds, {len(frames)} frames")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[3:] if len(sys.argv) > 2 else None)
