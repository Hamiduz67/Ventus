3D cinematic style for Kya Hoga Agar (owner approved 2026-12-05, "post this one from now on").
Set up a work folder outside the repo (copy these files there, make voice/ and out/ inside it):
- library: git clone --depth 1 https://github.com/lemomo-ai/lemo-opuscar ~/lemo-opuscar ; cd there; sh plugin/skills/lemo-opuscar/scripts/setup.sh deps
- tex/: npm pack three-globe -> package/example/img/{earth-blue-marble.jpg,earth-water.png}, package/example/clouds/clouds.png
- fonts/jost.woff2: npm pack @fontsource-variable/jost -> files/jost-latin-wght-normal.woff2
- voice: python3 studio/whatif/tts.py whatif/epNNN ; then in the work folder: ~/lemo-opuscar/.venv/bin/python voice.py <repo>/whatif/epNNN (writes voice/a..i.wav)
- edit subtitles in timeline.py, shots (SH) and titles (TT) in index.html, cues in mix.py ; LIB=~/lemo-opuscar sh build.sh (rename the output mp4 for the episode)
- review stills: cd ~/lemo-opuscar && node core/render/still.mjs <work folder> 0.4 5 10 --size 1080x1920
