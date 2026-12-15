"""Make the voice of the demo video: one audio file for each line of script.json, with the time of each word.

Voice: Kokoro-82M (Apache 2.0). It runs on this computer and needs Python 3.10 to 3.12: pip install kokoro soundfile
Your own voice: save a line as video/own_voice/<id>.wav. This script then uses your recording for this line.

Run: python voice.py <folder> [voice]
"""
import json
import os
import subprocess
import sys
import warnings

import numpy as np
import soundfile as sf

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
RATE = 24000


def speak(pipeline, text, voice, speed, sounds):
    marked = text
    for word, sound in sounds.items():  # longer names come first in script.json
        marked = marked.replace(word, f"\x00{list(sounds).index(word)}\x00")
    for i, (word, sound) in enumerate(sounds.items()):
        marked = marked.replace(f"\x00{i}\x00", f"[{word}](/{sound}/)")
    audio, words, offset = [], [], 0.0
    for part in pipeline(marked, voice=voice, speed=speed):
        samples = part.audio.numpy()
        for token in part.tokens:
            if token.start_ts is not None and any(ch.isalnum() for ch in token.text):
                words.append([offset + token.start_ts, offset + (token.end_ts or token.start_ts), token.text])
        audio.append(samples)
        offset += len(samples) / RATE
    return np.concatenate(audio), words


def trim(samples, level=0.004):
    loud = np.flatnonzero(np.abs(samples) > level)
    first, last = max(0, loud[0] - int(0.04 * RATE)), min(len(samples), loud[-1] + int(0.10 * RATE))
    return samples[first:last], first / RATE


def main(folder, voice=None):
    with open(os.path.join(HERE, "script.json"), encoding="utf-8") as handle:
        script = json.load(handle)
    os.makedirs(folder, exist_ok=True)
    pipeline, result, now = None, [], 0.6
    for line in script["lines"]:
        own, words = os.path.join(HERE, "own_voice", line["id"] + ".wav"), []
        if os.path.exists(own):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", own, "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
            samples = np.frombuffer(raw, dtype=np.float32)
        else:
            if pipeline is None:
                from kokoro import KPipeline
                pipeline = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
            samples, words = speak(pipeline, line["text"], voice or script["voice"], script["speed"], script["sounds"])
        samples, cut = trim(samples)
        sf.write(os.path.join(folder, line["id"] + ".wav"), samples, RATE)
        seconds = len(samples) / RATE
        result.append({**line, "start": round(now, 3), "end": round(now + seconds, 3),
                       "words": [[round(now + a - cut, 3), round(now + b - cut, 3), w] for a, b, w in words]})
        now += seconds + line["after"]
    with open(os.path.join(folder, "timeline.json"), "w", encoding="utf-8") as handle:
        json.dump({"total": round(now, 2), "lines": result}, handle, indent=1, ensure_ascii=False)
    for line in result:
        print(f"{line['start']:7.2f} {line['end']:7.2f}  {line['id']}")
    print("total", round(now, 2))


if __name__ == "__main__":
    main(*sys.argv[1:])
