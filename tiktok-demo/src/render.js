// Renders scene.html frame-by-frame and pipes JPEGs into ffmpeg.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const FPS = 30, DIR = __dirname;
const only = process.argv[2]; // optional: comma list of seconds -> stills

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.goto('file://' + path.join(DIR, 'scene.html'));
  const events = await page.evaluate(() => window.EVENTS);
  fs.writeFileSync(path.join(DIR, 'events.json'), JSON.stringify(events));

  const grab = t => page.evaluate(t => { window.draw(t); return document.getElementById('c').toDataURL('image/jpeg', 0.93); }, t);

  if (only) {
    for (const s of only.split(',')) {
      const d = await grab(parseFloat(s));
      fs.writeFileSync(path.join(DIR, `still_${s}.jpg`), Buffer.from(d.split(',')[1], 'base64'));
    }
    await browser.close(); return;
  }

  const ff = spawn('ffmpeg', ['-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '19', path.join(DIR, 'video_noaudio.mp4')],
    { stdio: ['pipe', 'ignore', 'inherit'] });
  const total = events.dur * FPS;
  for (let f = 0; f < total; f++) {
    const d = await grab(f / FPS);
    if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 150 === 0) console.log('frame', f, '/', total);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
})();
