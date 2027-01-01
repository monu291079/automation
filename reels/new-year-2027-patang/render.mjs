// node render.mjs --stills 0,1.5,...   -> stills   |   node render.mjs -> final mp4
// BUILD=<dir> sets where frames go. Audio: assets/voice_only.wav
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { spawnSync } from 'node:child_process';
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL, fileURLToPath } from 'node:url';
const ROOT = path.dirname(fileURLToPath(import.meta.url)), B = process.env.BUILD || path.join(ROOT, 'build');
const BLACK = process.argv.includes('--black'), NAME = BLACK ? 'new_year_2027_black_lyric_reel' : 'new_year_2027_patang_lyric_reel';
const FPS = 30, DUR = 30, i = process.argv.indexOf('--stills');
const times = i > 0 ? process.argv[i + 1].split(',').map(Number) : [...Array(FPS * DUR).keys()].map(k => k / FPS);
const dir = path.join(B, (i > 0 ? 'stills' : 'frames') + (BLACK ? '_black' : '')); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
const br = await chromium.launch();
await Promise.all([0, 1, 2, 3].map(async w => {
  const p = await br.newPage(); p.on('pageerror', e => console.error(e.message));
  await p.goto(pathToFileURL(path.join(ROOT, 'composition.html')).href + (BLACK ? '?black' : '')); await p.evaluate(() => window.ready);
  for (let k = w; k < times.length; k += 4) fs.writeFileSync(path.join(dir, String(k).padStart(5, '0') + '.jpg'), Buffer.from(await p.evaluate(t => window.jpg(t, .95), times[k]), 'base64'));
}));
await br.close();
if (i < 0) {
  fs.mkdirSync(path.join(ROOT, 'out'), { recursive: true });
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-framerate', '30', '-i', path.join(dir, '%05d.jpg'), '-i', path.join(ROOT, 'assets/voice_only.wav'),
    '-af', 'highpass=f=70,loudnorm=I=-14:TP=-1:LRA=9,aresample=48000,apad', '-t', String(DUR), '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', path.join(ROOT, `out/${NAME}.mp4`)], { stdio: 'inherit' });
  process.exit(r.status);
}
