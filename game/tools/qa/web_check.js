// QA web check for The Legend of Kiana: startup log and frame rate of a web export.
//
//   node game/tools/qa/web_check.js <export dir with index.html> <out dir> [--fight] [--fps-advisory]
//
// Serves the export on localhost, opens it in headless Chromium (Playwright), and:
//  1. records every console message; Godot's errors and warnings (and page errors) are problems
//  2. arena mode (the default build): restarts with R, opens and closes the Arena menu.
//     Other modes: title screen -> New Game -> File 1. Keyboard only, screenshots on the way
//  3. measures frames per second (requestAnimationFrame) for 8 s walking around
//  4. with --fight: starts "The Pack" (arena mode: from the Arena menu; other modes need a debug
//     export, F9 and the trial board), swings and dodges for 12 s and measures the frame rate
// --fps-advisory reports frame rates as WARN without failing (for CI runners).
// Writes <out>/web_report.json and screenshots; exit 1 on problems.
// Headless Chromium here renders WebGL in software (SwiftShader), so frame rates are a floor,
// not what a player's GPU gets: compare them run to run, and confirm drops on real hardware.
const { chromium } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');

const [dir, out] = process.argv.slice(2);
const fight = process.argv.includes('--fight');
// --fps-advisory (CI): software WebGL on a shared runner is noisy, so frame rates are
// reported as WARN instead of failing the run. Console errors and startup still fail.
const fpsAdvisory = process.argv.includes('--fps-advisory');
if (!dir || !out) {
  console.error('usage: node web_check.js <export dir> <out dir> [--fight] [--fps-advisory]');
  process.exit(2);
}
fs.mkdirSync(out, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'application/javascript', '.wasm': 'application/wasm',
  '.pck': 'application/octet-stream', '.png': 'image/png', '.svg': 'image/svg+xml' };

const server = http.createServer((req, res) => {
  const p = path.join(dir, decodeURIComponent(req.url.split('?')[0]) === '/' ? 'index.html'
    : decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(path.resolve(dir)) || !fs.existsSync(p)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream',
    'Cross-Origin-Opener-Policy': 'same-origin', 'Cross-Origin-Embedder-Policy': 'require-corp' });
  fs.createReadStream(p).pipe(res);
});

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function fps(page, ms) {
  return page.evaluate((ms) => new Promise((resolve) => {
    const times = [];
    const start = performance.now();
    function tick(t) {
      times.push(t);
      if (t - start < ms) requestAnimationFrame(tick);
      else {
        const gaps = times.slice(1).map((t, i) => t - times[i]).sort((a, b) => a - b);
        const avg = (times.length - 1) / ((times[times.length - 1] - times[0]) / 1000);
        resolve({ avg_fps: +avg.toFixed(1), worst_frame_ms: +gaps[gaps.length - 1].toFixed(1),
          p95_frame_ms: +gaps[Math.floor(gaps.length * 0.95)].toFixed(1),
          frames_over_33ms: gaps.filter((g) => g > 33.4).length, frames: gaps.length });
      }
    }
    requestAnimationFrame(tick);
  }), ms);
}

async function tap(page, key, hold = 60) {
  await page.keyboard.down(key);
  await sleep(hold);
  await page.keyboard.up(key);
  await sleep(120);
}

(async () => {
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const url = `http://127.0.0.1:${server.address().port}/index.html`;
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const log = [];
  page.on('console', (m) => log.push({ type: m.type(), text: m.text() }));
  page.on('pageerror', (e) => log.push({ type: 'pageerror', text: String(e) }));
  const report = { url, fight, steps: [] };
  const step = (name, ok, extra = {}) => {
    const advisory = fpsAdvisory && name.startsWith('frame rate') && !ok;
    report.steps.push({ name, ok: ok || advisory, advisory, ...extra });
    console.log(ok ? 'ok  ' : advisory ? 'WARN' : 'FAIL', name, JSON.stringify(extra));
  };
  try {
    await page.goto(url);
    const canvas = page.locator('canvas');
    await canvas.waitFor({ timeout: 60000 });
    // Godot's boot: wait for the engine to start drawing the title.
    let started = false;
    for (let i = 0; i < 120 && !started; i++) {
      await sleep(500);
      started = log.some((l) => /Godot Engine v4/.test(l.text));
    }
    await sleep(4000);
    step('engine starts', started);
    await page.screenshot({ path: path.join(out, 'web_01_title.png') });
    await canvas.click({ position: { x: 5, y: 5 } }); // focus the canvas (no button sits there)
    // Arena-only builds have no title screen: the boot scene names the mode in the console.
    const arena = log.some((l) => /Strive mode: arena/.test(l.text));
    report.mode = arena ? 'arena' : 'world';
    if (arena) {
      await tap(page, 'r');                 // restart the encounter
      await sleep(1500);
      await tap(page, 'm');                 // Arena menu, there and back
      await sleep(400);
      await page.screenshot({ path: path.join(out, 'web_02_arena_menu.png') });
      await tap(page, 'm');
      await sleep(400);
    } else {
      await tap(page, 'Enter');               // New Game (fresh browser profile: first button)
      await sleep(400);
      await page.screenshot({ path: path.join(out, 'web_02_file_select.png') });
      await tap(page, 'Enter');               // File 1
      await sleep(5000);
      await page.screenshot({ path: path.join(out, 'web_03_new_game.png') });
      await page.keyboard.down('d'); await sleep(1050); await page.keyboard.up('d');
      await page.keyboard.down('s'); await sleep(2500); await page.keyboard.up('s');
      await sleep(2500);
      await page.screenshot({ path: path.join(out, 'web_04_outside.png') });
    }
    const walk = fps(page, 8000);
    for (const k of ['a', 'w', 'd', 's']) { await page.keyboard.down(k); await sleep(1800); await page.keyboard.up(k); }
    report.fps_explore = await walk;
    step('frame rate while exploring', report.fps_explore.avg_fps >= 50, report.fps_explore);
    if (fight) {
      if (arena) {
        await tap(page, 'm');
        await tap(page, 'PageDown');                                         // Enemies tab
        for (let i = 0; i < 5; i++) await tap(page, 'ArrowDown');            // Encounter
        await tap(page, 'ArrowRight'); await tap(page, 'ArrowRight');        // The Pack
        await page.screenshot({ path: path.join(out, 'web_05_encounter.png') });
        await tap(page, 'ArrowDown');                                        // Start this encounter
      } else {
        await tap(page, 'F9');
        await sleep(3000);
        await page.keyboard.down('d'); await sleep(450); await page.keyboard.up('d'); // to the trial board
        await tap(page, 'e');
        await sleep(600);
        for (let i = 0; i < 3; i++) { await tap(page, 'Enter'); await sleep(250); } // page the board's text
        await tap(page, 'ArrowDown'); await tap(page, 'ArrowDown');            // trial 3, The Pack
        await page.screenshot({ path: path.join(out, 'web_05_trial_board.png') });
      }
      await tap(page, 'Enter');
      await sleep(2500);
      const busy = fps(page, 12000);
      for (let i = 0; i < 24; i++) {
        await tap(page, 'j', 40);
        if (i % 4 === 3) await tap(page, 'k', 40);
        await page.keyboard.down(['a', 'w', 'd', 's'][i % 4]); await sleep(200); await page.keyboard.up(['a', 'w', 'd', 's'][i % 4]);
        if (i === 6) await page.screenshot({ path: path.join(out, 'web_06_fight.png') });
      }
      report.fps_fight = await busy;
      step('frame rate in a busy fight', report.fps_fight.avg_fps >= 50 && report.fps_fight.frames_over_33ms <= 5, report.fps_fight);
      await page.screenshot({ path: path.join(out, 'web_07_after_fight.png') });
    }
  } catch (e) {
    step('web run', false, { error: String(e) });
  }
  const problems = log.filter((l) => l.type === 'error' || l.type === 'pageerror' || l.type === 'warning'
    || /SCRIPT ERROR|^ERROR:|^WARNING:|USER ERROR|USER WARNING/.test(l.text))
    .filter((l) => !/V-Sync|AudioContext was not allowed|GPU stall due to ReadPixels|WebGL: CONTEXT_LOST/.test(l.text));
  report.console_problems = problems;
  report.console = log.slice(0, 400);
  step('no errors or warnings in the browser console', problems.length === 0, { count: problems.length });
  fs.writeFileSync(path.join(out, 'web_report.json'), JSON.stringify(report, null, 2));
  await browser.close();
  server.close();
  const ok = report.steps.every((s) => s.ok);
  console.log('QA WEB', ok ? 'PASS' : 'FAIL');
  process.exit(ok ? 0 : 1);
})();
