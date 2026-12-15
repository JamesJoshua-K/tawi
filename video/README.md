# The demo video

`tawi-demo.mp4`: 2 minutes 2 seconds, with a voice and captions. The captions are also in `tawi-demo.srt`.

## What is real in the video

- **The app** is a film of the real website in `site/`. No screen was drawn by hand.
- **The tank levels** in the 3D camp are the results of our simulation for one outage in Liwa that starts on 1 March 2021 (`scene/outage.json`).
- **Each red and blue stripe** is one simulated outage (`scene/dots.json`).
- **The 3D camp** is an illustration. It does not show a real place or the product of a company.
- **The voice** is a computer voice (Kokoro). **The photos** show Liwa.

## How to make the video again

Each step writes in one build folder outside the repository. Replace `BUILD` with its path.

| Part | Command | Needs |
|---|---|---|
| Tank levels | `python scene/make_outage.py` and `python scene/make_dots.py` | numpy, pandas |
| 3D shots | `python scene/scene.py shot <name> BUILD/frames/<name>` for arrive, buy, drain, empty, crowd, nine and dusk | bpy 5.3 (Blender), a graphics card |
| Voice | `python voice.py BUILD/voice` | Python 3.10 to 3.12, kokoro, soundfile |
| App | `python film_app.py http://127.0.0.1:8765/ BUILD/voice/timeline.json BUILD/film` while the website runs | Playwright |
| Video | `python make_video.py BUILD` | Playwright, numpy, ffmpeg |

The text of the voice is in `script.json`. To use your own voice, save a line as `own_voice/<id>.wav` and do the last three steps again.

## Licences

| Part | Licence |
|---|---|
| Video and pitch deck | CC BY-SA 4.0, because they contain photos with this licence |
| `photos/dune.jpg`: [Liwa Desert - Empty Quarter](https://commons.wikimedia.org/wiki/File:Liwa_Desert_-_Empty_Quarter_-_Abu_Dhabi_UAE_2.jpg), Eugfralan2 | CC BY-SA 4.0 |
| `photos/haze.jpg`: [Liwa desert](https://commons.wikimedia.org/wiki/File:Liwa_desert.jpg), ShiluGeo1PU | CC BY-SA 4.0 |
| `photos/oasis.jpg`: [Liwa Oasis palm trees with the desert view](https://commons.wikimedia.org/wiki/File:Liwa_Oasis_palm_trees_with_the_desert_view.jpg), Josephyousry | CC BY-SA 4.0 |
| `photos/satellite.jpg`: [Liwa Oasis and the Rub' al Khali Desert](https://commons.wikimedia.org/wiki/File:Liwa_Oasis_and_the_Rub%27_al_Khali_Desert_(MODIS_2022-08-31).jpg), MODIS Land Rapid Response Team, NASA GSFC | Public domain |

We made the photos smaller and cropped them.
