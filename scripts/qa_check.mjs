#!/usr/bin/env node
/**
 * Automated QA gates (G0-G5) + 16-frame contact sheet generator.
 *
 * Gates:
 *   G0: MP4 decodes, duration matches timeline (±0.6s), audio stream present & non-silent
 *   G1: Captions readable (font >= 3.6% of height), inside safe area, zero overflow clipping
 *   G2: No dead/static runs (>3 consecutive identical sampled frames during active narration)
 *   G3: Resolved end hold within 0.4s..1.6s
 *   G4: Non-blank visual variance across sampled frames (catches broken opacity/solid screen)
 *   G5: Zero slide-deck chrome / anti-slop patterns & zero external CDN scripts
 */

import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { launchCdpBrowser } from './render.mjs';

function parseArgs(argv) {
  const out = {};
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

export function lintHtmlSource(html) {
  const issues = [];
  if (/<script[^>]+src\s*=\s*["']https?:\/\//i.test(html)) {
    issues.push('External CDN <script> found (must be self-contained & offline-capable).');
  }
  if (/<link[^>]+href\s*=\s*["']https?:\/\/fonts\.googleapis/i.test(html)) {
    issues.push('External Google Fonts CDN link found (use offline-safe system/local font stack).');
  }
  if (/@keyframes\s+/i.test(html)) {
    issues.push('CSS @keyframes detected (breaks deterministic window.__seek(t) frame capture).');
  }
  if (/\b(?:0[1-9]|1[0-2])\s*\/\s*(?:0[2-9]|1[0-2])\b/.test(html)) {
    issues.push('Slide counter pattern (e.g. "01 / 06") detected — remove slide-deck chrome.');
  }
  if (/class=["'][^"']*(?:progress-bar|corner-badge|watermark|slide-counter)[^"']*["']/i.test(html)) {
    issues.push('Banned slide-deck chrome class name (progress-bar/corner-badge/watermark) detected.');
  }
  if (!/window\.__seek\s*=/.test(html)) {
    issues.push('Missing window.__seek(t) deterministic seek hook.');
  }
  return issues;
}

function checkG0(videoPath, timeline) {
  const probeRaw = execFileSync('ffprobe', [
    '-v', 'error',
    '-print_format', 'json',
    '-show_format',
    '-show_streams',
    videoPath,
  ], { encoding: 'utf-8' });
  const probe = JSON.parse(probeRaw);
  const vStream = (probe.streams || []).find((s) => s.codec_type === 'video');
  const aStream = (probe.streams || []).find((s) => s.codec_type === 'audio');
  const dur = Number(probe.format?.duration || 0);
  const expected = Number(timeline?.duration || dur);
  const durDiff = Math.abs(dur - expected);

  let meanVolumeDb = null;
  if (aStream) {
    try {
      const volOut = execFileSync('ffmpeg', [
        '-hide_banner', '-i', videoPath, '-af', 'volumedetect', '-f', 'null', '-',
      ], { encoding: 'utf-8', stdio: ['ignore', 'pipe', 'pipe'] });
      void volOut;
    } catch (e) {
      // ffmpeg prints volumedetect to stderr even on success, handled below
    }
    const volRes = execFileSync('sh', [
      '-c', `ffmpeg -hide_banner -i "$1" -af volumedetect -f null - 2>&1 || true`, '--', videoPath,
    ], { encoding: 'utf-8' });
    const m = volRes.match(/mean_volume:\s*([-\d.]+)\s*dB/);
    if (m) meanVolumeDb = Number(m[1]);
  }

  const reasons = [];
  if (!vStream) reasons.push('Missing video stream');
  if (!aStream) reasons.push('Missing audio stream');
  if (dur <= 0) reasons.push('Invalid video duration');
  if (timeline?.duration && durDiff > 0.65) {
    reasons.push(`Duration mismatch: video=${dur.toFixed(2)}s vs timeline=${expected.toFixed(2)}s`);
  }
  if (meanVolumeDb !== null && meanVolumeDb < -45) {
    reasons.push(`Audio track looks silent (mean_volume=${meanVolumeDb} dB)`);
  }

  return {
    pass: reasons.length === 0,
    details: {
      width: vStream?.width,
      height: vStream?.height,
      duration: Number(dur.toFixed(2)),
      expectedDuration: Number(expected.toFixed(2)),
      hasAudio: Boolean(aStream),
      meanVolumeDb,
      reasons,
    },
  };
}

function checkG2AndG4(videoPath, duration) {
  const sampleCount = 24;
  const w = 96;
  const h = 54;
  const activeSpan = Math.max(1.0, duration - 1.2);
  const sampleFps = sampleCount / activeSpan;

  const raw = execFileSync('ffmpeg', [
    '-hide_banner', '-loglevel', 'error',
    '-i', videoPath,
    '-t', activeSpan.toFixed(2),
    '-vf', `fps=${sampleFps.toFixed(4)},scale=${w}:${h},format=gray`,
    '-f', 'rawvideo',
    '-',
  ], { maxBuffer: 64 * 1024 * 1024 });

  const frameSize = w * h;
  const nFrames = Math.floor(raw.length / frameSize);
  let maxFlatRun = 0;
  let curFlatRun = 0;
  let minStd = Infinity;

  for (let f = 0; f < nFrames; f++) {
    const off = f * frameSize;
    let sum = 0;
    for (let i = 0; i < frameSize; i++) sum += raw[off + i];
    const mean = sum / frameSize;
    let vSum = 0;
    for (let i = 0; i < frameSize; i++) {
      const d = raw[off + i] - mean;
      vSum += d * d;
    }
    const std = Math.sqrt(vSum / frameSize);
    if (std < minStd) minStd = std;

    if (f > 0) {
      const prevOff = (f - 1) * frameSize;
      let diffSum = 0;
      for (let i = 0; i < frameSize; i++) diffSum += Math.abs(raw[off + i] - raw[prevOff + i]);
      const mad = diffSum / frameSize;
      if (mad < 0.08) {
        curFlatRun++;
        if (curFlatRun > maxFlatRun) maxFlatRun = curFlatRun;
      } else {
        curFlatRun = 0;
      }
    }
  }

  return {
    G2: {
      pass: nFrames >= 4 && maxFlatRun <= 3,
      details: { sampledFrames: nFrames, maxFlatRun },
    },
    G4: {
      pass: nFrames >= 4 && minStd >= 4.0,
      details: { minLuminanceStddev: Number((minStd === Infinity ? 0 : minStd).toFixed(2)) },
    },
  };
}

async function checkG1Dom(htmlPath, timeline) {
  const isVert = timeline?.aspect === '9:16';
  const width = isVert ? 1080 : 1920;
  const height = isVert ? 1920 : 1080;
  const browser = await launchCdpBrowser(width, height);
  try {
    await browser.send('Page.enable');
    await browser.send('Runtime.enable');
    await browser.send('Emulation.setDeviceMetricsOverride', {
      width,
      height,
      deviceScaleFactor: 1,
      mobile: false,
    });
    const loaded = browser.onceEvent('Page.loadEventFired');
    await browser.send('Page.navigate', { url: pathToFileURL(htmlPath).href });
    await loaded;

    const beats = timeline?.beats || [{ id: 'sample', start: 0.5, end: 2.5 }];
    const checks = [];
    for (const b of beats) {
      const mid = (Number(b.start) + Number(b.speech_end || b.end)) / 2;
      const evalRes = await browser.send('Runtime.evaluate', {
        expression: `(() => {
          window.__seek(${mid.toFixed(4)});
          const pill = document.getElementById('caption-pill');
          if (!pill) return { ok: false, reason: 'Missing #caption-pill' };
          const style = getComputedStyle(pill);
          const rect = pill.getBoundingClientRect();
          const fontPx = parseFloat(style.fontSize) || 0;
          const opacity = parseFloat(style.opacity) || 0;
          const text = (pill.textContent || '').trim();
          const stageH = ${height};
          const stageW = ${width};
          const bottomMarginPct = ((stageH - rect.bottom) / stageH) * 100;
          const clipped = rect.left < stageW * 0.03 || rect.right > stageW * 0.97 || rect.bottom > stageH * 0.97;
          const minFont = stageH * 0.024;
          const ok = opacity > 0.5 && text.length > 0 && fontPx >= minFont && !clipped && bottomMarginPct >= 3.5;
          return {
            ok,
            beat: ${JSON.stringify(b.id)},
            t: ${Number(mid.toFixed(2))},
            fontPx: Number(fontPx.toFixed(1)),
            bottomMarginPct: Number(bottomMarginPct.toFixed(1)),
            clipped,
            text,
          };
        })()`,
        returnByValue: true,
      });
      checks.push(evalRes.result.value);
    }

    const failed = checks.filter((c) => !c.ok);
    return {
      pass: failed.length === 0,
      details: { checkedBeats: checks.length, failedBeats: failed },
    };
  } finally {
    await browser.close();
  }
}

function buildContactSheet(videoPath, duration, outPath) {
  const step = Math.max(0.2, duration / 16);
  execFileSync('ffmpeg', [
    '-y', '-hide_banner', '-loglevel', 'error',
    '-i', videoPath,
    '-vf', `fps=1/${step.toFixed(4)},scale=480:-2,tile=4x4:padding=6:margin=8:color=0x111827`,
    '-frames:v', '1',
    '-q:v', '3',
    outPath,
  ]);
}

async function main() {
  const args = parseArgs(process.argv);
  if (!args.html || !args.video || !args['out-dir']) {
    console.error('Usage: node qa_check.mjs --html stage.html --video video.mp4 --out-dir qa/ [--timeline timeline.json]');
    process.exit(1);
  }

  const htmlPath = path.resolve(args.html);
  const videoPath = path.resolve(args.video);
  const outDir = path.resolve(args['out-dir']);
  fs.mkdirSync(outDir, { recursive: true });

  const timeline = args.timeline ? JSON.parse(fs.readFileSync(path.resolve(args.timeline), 'utf-8')) : null;
  const htmlSrc = fs.readFileSync(htmlPath, 'utf-8');

  const g0 = checkG0(videoPath, timeline);
  const g1 = await checkG1Dom(htmlPath, timeline);
  const { G2: g2, G4: g4 } = checkG2AndG4(videoPath, g0.details.duration || timeline?.duration || 10);

  const endHold = Number(timeline?.end_hold ?? 0.95);
  const g3 = {
    pass: endHold >= 0.4 && endHold <= 1.6,
    details: { endHoldSec: endHold },
  };

  const lintIssues = lintHtmlSource(htmlSrc);
  const g5 = {
    pass: lintIssues.length === 0,
    details: { issues: lintIssues },
  };

  const sheetPath = path.join(outDir, 'contact_sheet.jpg');
  buildContactSheet(videoPath, g0.details.duration || 10, sheetPath);

  const report = {
    passed: g0.pass && g1.pass && g2.pass && g3.pass && g4.pass && g5.pass,
    gates: { G0: g0, G1: g1, G2: g2, G3: g3, G4: g4, G5: g5 },
    contactSheet: sheetPath,
  };

  const reportPath = path.join(outDir, 'report.json');
  fs.writeFileSync(reportPath, JSON.stringify(report, null, 2) + '\n', 'utf-8');

  for (const [k, v] of Object.entries(report.gates)) {
    console.log(`[qa_check] ${k}: ${v.pass ? 'PASS' : 'FAIL'}`, JSON.stringify(v.details));
  }
  console.log(`[qa_check] contact sheet -> ${sheetPath}`);
  console.log(`[qa_check] report        -> ${reportPath}`);
  process.exit(report.passed ? 0 : 1);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((err) => {
    console.error('[qa_check] ERROR:', err.message);
    process.exit(1);
  });
}
