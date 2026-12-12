#!/usr/bin/env node
/**
 * Unit & end-to-end smoke tests for qa_check.mjs and render.mjs.
 * Uses Node.js 22 built-in node:test (zero external dependencies).
 */

import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { lintHtmlSource } from '../scripts/qa_check.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

test('lintHtmlSource passes on templates/stage.html', () => {
  const html = fs.readFileSync(path.join(ROOT, 'templates/stage.html'), 'utf-8');
  const issues = lintHtmlSource(html);
  assert.deepEqual(issues, []);
});

test('lintHtmlSource flags anti-slop & security violations', () => {
  const bad = `
    <html>
      <script src="https://cdn.example.com/gsap.min.js"></script>
      <style>@keyframes spin { from { opacity: 0; } to { opacity: 1; } }</style>
      <div class="corner-badge">02 / 06</div>
    </html>
  `;
  const issues = lintHtmlSource(bad);
  assert.ok(issues.length >= 4, `Expected >=4 lint issues, got: ${JSON.stringify(issues)}`);
});

test('end-to-end smoke render + QA gates on templates/stage.html', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'videxp-smoke-'));
  try {
    const beatsPath = path.join(tmp, 'beats.json');
    fs.writeFileSync(beatsPath, JSON.stringify({
      title: 'Smoke Test',
      style: 'midnight-tech',
      aspect: '16:9',
      beats: [
        { id: 'demo', mood: 'punch', text: 'Deterministic motion graphics rendered locally.' },
      ],
    }));

    const audioDir = path.join(tmp, 'audio');
    execFileSync('python3', [
      path.join(ROOT, 'scripts/tts_align.py'),
      '--input', beatsPath,
      '--out-dir', audioDir,
      '--engine', 'espeak',
      '--end-hold', '0.8',
    ]);

    execFileSync('python3', [
      path.join(ROOT, 'scripts/audio_mix.py'),
      '--timeline', path.join(audioDir, 'timeline.json'),
      '--narration', path.join(audioDir, 'narration.wav'),
      '--out', path.join(audioDir, 'master.wav'),
    ]);

    // Wire timeline.js into a copy of stage.html
    const stageHtml = fs.readFileSync(path.join(ROOT, 'templates/stage.html'), 'utf-8')
      .replace('<!-- <script src="audio/timeline.js"></script> -->', '<script src="audio/timeline.js"></script>');
    const stagePath = path.join(tmp, 'index.html');
    fs.writeFileSync(stagePath, stageHtml);

    const mp4Path = path.join(tmp, 'smoke.mp4');
    execFileSync('node', [
      path.join(ROOT, 'scripts/render.mjs'),
      '--html', stagePath,
      '--audio', path.join(audioDir, 'master.wav'),
      '--timeline', path.join(audioDir, 'timeline.json'),
      '--out', mp4Path,
      '--fps', '12',
    ]);
    assert.ok(fs.existsSync(mp4Path) && fs.statSync(mp4Path).size > 10000);

    const qaDir = path.join(tmp, 'qa');
    execFileSync('node', [
      path.join(ROOT, 'scripts/qa_check.mjs'),
      '--html', stagePath,
      '--video', mp4Path,
      '--timeline', path.join(audioDir, 'timeline.json'),
      '--out-dir', qaDir,
    ]);

    const report = JSON.parse(fs.readFileSync(path.join(qaDir, 'report.json'), 'utf-8'));
    assert.equal(report.passed, true, `QA failed: ${JSON.stringify(report.gates, null, 2)}`);
    assert.ok(fs.existsSync(path.join(qaDir, 'contact_sheet.jpg')));
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});
