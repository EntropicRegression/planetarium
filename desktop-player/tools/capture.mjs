// Captures frames of the desktop player through headless Chrome (DevTools protocol, no packages).
// Usage: node capture.mjs <chrome.exe> <out-dir> <page-url-with-{pack}> <pack-name>...
// The page must set document.title to "DONE ..." or "ERROR ..." when its frame is ready
// (demo/index.html?capture=1 does). GPL-3.0-or-later.
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [chrome, outDir, urlTemplate, ...packs] = process.argv.slice(2);
const port = 9300 + Math.floor(Math.random() * 500);
const profile = mkdtempSync(join(tmpdir(), 'pp-capture-'));
const browser = spawn(chrome, [
  '--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  // CAPTURE_GPU=1: the real GPU (hardware video decode, real timings) instead of SwiftShader.
  ...(process.env.CAPTURE_GPU ? ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] : ['--enable-unsafe-swiftshader']),
  '--hide-scrollbars', '--force-device-scale-factor=1', '--autoplay-policy=no-user-gesture-required', 'about:blank',
], { stdio: 'ignore' });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function target() {
  for (let i = 0; i < 100; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = list.find((t) => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch (e) { /* not up yet */ }
    await sleep(200);
  }
  throw new Error('Chrome did not start');
}

const ws = new WebSocket(await target());
await new Promise((r) => ws.addEventListener('open', r, { once: true }));
let nextId = 1;
const waiting = new Map();
ws.addEventListener('message', (e) => {
  const msg = JSON.parse(e.data);
  if (msg.id && waiting.has(msg.id)) {
    waiting.get(msg.id)(msg);
    waiting.delete(msg.id);
  } else if (msg.method === 'Runtime.consoleAPICalled') {
    console.log('  console:', msg.params.args.map((a) => a.value ?? a.description).join(' '));
  }
});
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = nextId++;
  waiting.set(id, (msg) => (msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result)));
  ws.send(JSON.stringify({ id, method, params }));
});

await send('Runtime.enable');
for (const pack of packs) {
  const url = urlTemplate.replaceAll('{pack}', pack);
  const [w, h] = [Number(new URL(url).searchParams.get('w')) || 1080, Number(new URL(url).searchParams.get('h')) || 2400];
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  let title = '';
  const deadline = Date.now() + (Number(process.env.CAPTURE_TIMEOUT_SEC) || 60) * 1000;
  while (Date.now() < deadline && !/^(DONE|ERROR)/.test(title)) {
    await sleep(100);
    // A page busy in a loop does not answer: give up on that poll rather than hang.
    const answer = await Promise.race([send('Runtime.evaluate', { expression: 'document.title', returnByValue: true }), sleep(5000)]);
    if (answer) title = answer.result.value || '';
    else console.log('  (page not answering)');
  }
  if (!/^(DONE|ERROR)/.test(title)) console.log(`  timed out; last title: ${title}`);
  const shot = await send('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: w, height: h, scale: 1 } });
  const file = join(outDir, `${process.env.CAPTURE_PREFIX || 'desktop-'}${pack.replace(/\W+/g, '-').replace(/^-|-$/g, '')}.png`);
  writeFileSync(file, Buffer.from(shot.data, 'base64'));
  console.log(`${pack}: ${title} -> ${file}`);
}
ws.close();
browser.kill();
browser.on('exit', () => { try { rmSync(profile, { recursive: true, force: true }); } catch (e) { /* still in use */ } });
