#!/usr/bin/env node
/**
 * Deterministic Chromium frame-stepped renderer -> H.264 MP4 via FFmpeg.
 *
 * Zero external npm dependencies: uses Node.js 22 built-in WebSocket + Chrome DevTools Protocol.
 * Calls window.__seek(t) for every frame and pipes PNG buffers directly into FFmpeg.
 */

import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

function parseArgs(argv) {
  const out = { fps: 30, crf: 18 };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    if (k.startsWith('--')) {
      const name = k.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) out[name] = true;
      else { out[name] = next; i++; }
    }
  }
  return out;
}

export function findChrome() {
  if (process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH)) {
    return process.env.CHROME_PATH;
  }
  const candidates = [
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
  ];
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  throw new Error('Chrome/Chromium binary not found. Set CHROME_PATH or install Chrome/Chromium.');
}

export async function launchCdpBrowser(width, height) {
  const chromeBin = findChrome();
  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'videxp-chrome-'));
  const chrome = spawn(chromeBin, [
    '--headless=new',
    '--no-sandbox',
    '--disable-dev-shm-usage',
    '--disable-background-timer-throttling',
    '--disable-renderer-backgrounding',
    '--hide-scrollbars',
    '--mute-audio',
    '--remote-debugging-port=0',
    `--window-size=${width},${height}`,
    `--user-data-dir=${userDataDir}`,
    'about:blank',
  ], { stdio: ['ignore', 'ignore', 'pipe'] });

  const debugPort = await new Promise((resolve, reject) => {
    let stderr = '';
    const timer = setTimeout(() => reject(new Error(`Timed out waiting for Chrome DevTools:\n${stderr}`)), 15000);
    chrome.stderr.on('data', (chunk) => {
      stderr += chunk.toString();
      const m = stderr.match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)\//);
      if (m) { clearTimeout(timer); resolve(Number(m[1])); }
    });
    chrome.once('exit', (code) => {
      clearTimeout(timer);
      reject(new Error(`Chrome exited early (${code}):\n${stderr}`));
    });
  });

  const targets = await fetch(`http://127.0.0.1:${debugPort}/json/list`).then((r) => r.json());
  const pageTarget = targets.find((t) => t.type === 'page') || targets[0];
  if (!pageTarget?.webSocketDebuggerUrl) {
    throw new Error('No page DevTools target found.');
  }

  const ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener('open', resolve, { once: true });
    ws.addEventListener('error', reject, { once: true });
  });

  let nextId = 1;
  const pending = new Map();
  const listeners = new Map();

  ws.addEventListener('message', (ev) => {
    const msg = JSON.parse(String(ev.data));
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(`CDP ${msg.error.code}: ${msg.error.message}`));
      else resolve(msg.result);
    } else if (msg.method && listeners.has(msg.method)) {
      for (const fn of listeners.get(msg.method)) fn(msg.params);
    }
  });

  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });

  const onceEvent = (method, timeoutMs = 15000) => new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`Timeout waiting for ${method}`)), timeoutMs);
    const arr = listeners.get(method) || [];
    const wrapped = (params) => {
      clearTimeout(timer);
      listeners.set(method, (listeners.get(method) || []).filter((f) => f !== wrapped));
      resolve(params);
    };
    arr.push(wrapped);
    listeners.set(method, arr);
  });

  const close = async () => {
    try { ws.close(); } catch {}
    try { chrome.kill('SIGTERM'); } catch {}
    await new Promise((r) => setTimeout(r, 150));
    fs.rmSync(userDataDir, { recursive: true, force: true });
  };

  return { send, onceEvent, close };
}

async function renderSegment({ htmlUrl, width, height, fps, crf, frameFormat, startFrame, endFrame, outPath, workerIdx, onProgress }) {
  const ffCodec = frameFormat === 'png' ? 'png' : 'mjpeg';
  const captureParams = frameFormat === 'png' ? { format: 'png' } : { format: 'jpeg', quality: 94 };
  const browser = await launchCdpBrowser(width, height);
  try {
    await browser.send('Page.enable');
    await browser.send('Runtime.enable');
    await browser.send('Emulation.setDeviceMetricsOverride', {
      width, height, deviceScaleFactor: 1, mobile: false,
    });
    const loaded = browser.onceEvent('Page.loadEventFired');
    await browser.send('Page.navigate', { url: htmlUrl });
    await loaded;
    await browser.send('Runtime.evaluate', {
      expression: `(async () => { await document.fonts.ready; window.dispatchEvent(new Event("resize")); })()`,
      awaitPromise: true,
    });

    const ff = spawn('ffmpeg', [
      '-y', '-hide_banner', '-loglevel', 'error',
      '-f', 'image2pipe',
      '-vcodec', ffCodec,
      '-framerate', String(fps),
      '-i', '-',
      '-c:v', 'libx264',
      '-preset', 'fast',
      '-crf', String(crf),
      '-pix_fmt', 'yuv420p',
      outPath,
    ], { stdio: ['pipe', 'ignore', 'pipe'] });

    let ffErr = '';
    ff.stderr.on('data', (d) => { ffErr += d.toString(); });

    for (let f = startFrame; f < endFrame; f++) {
      const t = f / fps;
      await browser.send('Runtime.evaluate', {
        expression: `window.__seek(${t.toFixed(5)}); void document.body.offsetHeight;`,
      });
      const shot = await browser.send('Page.captureScreenshot', captureParams);
      const buf = Buffer.from(shot.data, 'base64');
      if (!ff.stdin.write(buf)) {
        await new Promise((r) => ff.stdin.once('drain', r));
      }
      onProgress();
    }

    ff.stdin.end();
    const exitCode = await new Promise((resolve) => ff.once('close', resolve));
    if (exitCode !== 0) {
      throw new Error(`Worker ${workerIdx} FFmpeg exited with code ${exitCode}:\n${ffErr}`);
    }
  } finally {
    await browser.close();
  }
}

async function main() {
  const args = parseArgs(process.argv);
  if (!args.html || !args.out) {
    console.error('Usage: node render.mjs --html stage.html --out video.mp4 [--audio master.wav] [--timeline timeline.json] [--fps 30] [--width 1920] [--height 1080] [--workers 2]');
    process.exit(1);
  }

  const htmlPath = path.resolve(args.html);
  const htmlUrl = pathToFileURL(htmlPath).href;
  const outPath = path.resolve(args.out);
  const fps = Math.max(1, Number(args.fps) || 30);
  const crf = Number(args.crf) || 18;
  const frameFormat = args.format === 'png' ? 'png' : 'jpeg';
  fs.mkdirSync(path.dirname(outPath), { recursive: true });

  const timeline = args.timeline ? JSON.parse(fs.readFileSync(path.resolve(args.timeline), 'utf-8')) : null;
  const initW = args.width ? Number(args.width) : (timeline?.aspect === '9:16' ? 1080 : 1920);
  const initH = args.height ? Number(args.height) : (timeline?.aspect === '9:16' ? 1920 : 1080);

  // Probe stage metadata once
  let width = initW;
  let height = initH;
  let duration = args.duration ? Number(args.duration) : Number(timeline?.duration || 0);
  if (!duration || (!args.width && !timeline?.aspect)) {
    const probe = await launchCdpBrowser(initW, initH);
    try {
      await probe.send('Page.enable');
      await probe.send('Runtime.enable');
      const loaded = probe.onceEvent('Page.loadEventFired');
      await probe.send('Page.navigate', { url: htmlUrl });
      await loaded;
      const metaEval = await probe.send('Runtime.evaluate', {
        expression: 'window.__getMeta ? window.__getMeta() : {}',
        returnByValue: true,
      });
      const meta = metaEval.result.value || {};
      if (!args.width && meta.width) width = Number(meta.width);
      if (!args.height && meta.height) height = Number(meta.height);
      if (!duration) duration = Number(meta.duration || 10);
    } finally {
      await probe.close();
    }
  }

  const totalFrames = Math.max(1, Math.ceil(duration * fps));
  const defaultWorkers = totalFrames >= 60 ? Math.min(4, Math.max(1, os.cpus().length)) : 1;
  const workers = Math.max(1, Math.min(totalFrames, Number(args.workers) || defaultWorkers));
  console.log(`[render] ${width}x${height} @ ${fps}fps (${frameFormat}), duration=${duration.toFixed(2)}s (${totalFrames} frames, workers=${workers})`);

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'videxp-parts-'));
  const t0 = Date.now();
  let completed = 0;
  const stepLog = Math.max(1, Math.floor(totalFrames / 8));
  const onProgress = () => {
    completed++;
    if (completed % stepLog === 0 || completed === totalFrames) {
      const pct = ((completed / totalFrames) * 100).toFixed(0);
      const elapsed = ((Date.now() - t0) / 1000).toFixed(1);
      console.log(`[render] ${pct}% (${completed}/${totalFrames}) elapsed=${elapsed}s`);
    }
  };

  try {
    const partPaths = [];
    const jobs = [];
    const chunk = Math.ceil(totalFrames / workers);
    for (let w = 0; w < workers; w++) {
      const startFrame = w * chunk;
      const endFrame = Math.min(totalFrames, startFrame + chunk);
      if (startFrame >= endFrame) break;
      const partPath = path.join(tmpDir, `part_${w}.mp4`);
      partPaths.push(partPath);
      jobs.push(renderSegment({
        htmlUrl, width, height, fps, crf, frameFormat,
        startFrame, endFrame, outPath: partPath, workerIdx: w, onProgress,
      }));
    }
    await Promise.all(jobs);

    // Concatenate segments + mux audio
    const concatList = path.join(tmpDir, 'concat.txt');
    fs.writeFileSync(concatList, partPaths.map((p) => `file '${p.replace(/'/g, "'\\''")}'`).join('\n') + '\n');

    const muxArgs = [
      '-y', '-hide_banner', '-loglevel', 'error',
      '-f', 'concat', '-safe', '0', '-i', concatList,
    ];
    if (args.audio) {
      muxArgs.push('-i', path.resolve(args.audio));
    }
    muxArgs.push('-c:v', 'copy', '-movflags', '+faststart');
    if (args.audio) {
      muxArgs.push('-c:a', 'aac', '-b:a', '192k', '-shortest');
    }
    muxArgs.push(outPath);

    await new Promise((resolve, reject) => {
      const mux = spawn('ffmpeg', muxArgs, { stdio: ['ignore', 'ignore', 'pipe'] });
      let err = '';
      mux.stderr.on('data', (d) => { err += d.toString(); });
      mux.once('close', (code) => (code === 0 ? resolve() : reject(new Error(`FFmpeg mux failed (${code}):\n${err}`))));
    });
    console.log(`[render] wrote ${outPath}`);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((err) => {
    console.error('[render] ERROR:', err.message);
    process.exit(1);
  });
}
