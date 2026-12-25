// node tools/tiles/render.mjs sheet|video <out folder> [scene]   needs Chrome and ffmpeg
import { spawn, execFileSync } from 'child_process';
import fs from 'fs';
import path from 'path';
const [mode, out, only] = process.argv.slice(2), FPS = 30, LONG = { barrapp: 14, unibox: 8, forja: 8 }, port = 9400 + Math.floor(Math.random() * 500), z = t => new Promise(r => setTimeout(r, t));
const profile = fs.mkdtempSync(path.join(out, 'chrome-'));
const chrome = spawn('google-chrome-stable', ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, 'file://' + path.join(import.meta.dirname, 'tiles.html')], { stdio: 'ignore' });
let tab;
for (let i = 0; i < 50 && !tab; i++) { await z(200); try { tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x => x.type === 'page'); } catch {} }
const ws = new WebSocket(tab.webSocketDebuggerUrl), wait = {}; let id = 0;
await new Promise(r => ws.onopen = r);
ws.onmessage = m => { const d = JSON.parse(m.data); wait[d.id]?.(d.result); };
const run = expression => new Promise((r, no) => { wait[++id] = d => d.exceptionDetails ? no(new Error(d.exceptionDetails.exception?.description)) : r(d.result.value); ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression, awaitPromise: true, returnByValue: true } })); });
const shot = async (name, t) => Buffer.from(await run(`frame('${name}',${t}),document.querySelector('canvas').toDataURL('image/jpeg',.95).slice(23)`), 'base64');
await z(600); await run('window.ready');
// The real app screens in the barrapp picture: [recording, from, seconds].
if (!only || only === 'barrapp') for (const [name, [file, from, long]] of Object.entries({ wait: ['demo-ui.mp4', 5.5, 8.4], replay: ['demo-score.mp4', 4.2, 4] })) {
  const dir = path.join(profile, name); fs.mkdirSync(dir);
  execFileSync('ffmpeg', ['-v', 'error', '-ss', from, '-i', path.join(import.meta.dirname, '../../barrapp', file), '-t', long, '-vf', `fps=${FPS}`, '-q:v', '2', `${dir}/%04d.jpg`]);
  await run(`load('${name}',${JSON.stringify(fs.readdirSync(dir).sort().map(f => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(dir, f), 'base64')))})`);
}
if (!only || only === 'forja') await run(`load('forja',${JSON.stringify((await run('LOGOS')).map(n => 'data:image/svg+xml;base64,' + fs.readFileSync(path.join(import.meta.dirname, '../../forja/logos', n + '.svg'), 'base64')))})`);
for (const name of only ? [only] : Object.keys(LONG)) {
  if (mode === 'sheet') { for (let i = 0; i < 16; i++) fs.writeFileSync(`${out}/${name}-${String(i).padStart(2, '0')}.jpg`, await shot(name, (i + .5) / 16 * LONG[name])); continue; }
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', FPS, '-c:v', 'mjpeg', '-i', '-', '-vf', 'scale=1056:792:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '23', '-preset', 'slow', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', '-an', `${out}/${name}-tile.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < FPS * LONG[name]; i++) if (!ff.stdin.write(await shot(name, i / FPS))) await new Promise(r => ff.stdin.once('drain', r));
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
}
chrome.kill(); await z(300); fs.rmSync(profile, { recursive: true, force: true }); process.exit(0);
