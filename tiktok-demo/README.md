# EMBERFALL – TikTok series demo

`EMBERFALL_EP1.mp4`: 30 s vertical (1080×1920) episode with generated sound.

Rebuild (needs Node + Playwright, Python + numpy, ffmpeg):

```
cd tiktok-demo/src
node render.js              # renders video_noaudio.mp4 + events.json
python3 audio.py .          # writes audio.wav synced to events
ffmpeg -i video_noaudio.mp4 -i audio.wav -c:v copy -c:a aac -shortest ../EMBERFALL_EP1.mp4
```

`node render.js 2,12,22` writes still frames for quick previews.
