// Capture the unchanged Follow Vehicle camera at simulator time 72 s without
// accelerating the simulator clock, so moving service equipment is readable.
import { createHash } from 'node:crypto';
import { readFile, stat, writeFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const packageExe = path.join(root,
  'unreal/RampLabViewer/Intermediate/goal53-fence-lift086-saved-package/Windows/RampLabViewer.exe');
const game = path.join(path.dirname(packageExe), 'RampLabViewer/Binaries/Win64/RampLabViewer.exe');
const label = 'goal53-service-follow-1x-20261117';
const image = path.join(root, `evidence/goal53/after/${label}.png`);
const log = path.join(root, `evidence/goal53/runtime/${label}.log`);
const index = path.join(root, `evidence/goal53/runtime/${label}-index.json`);
const sha = async file => createHash('sha256').update(await readFile(file)).digest('hex').toUpperCase();
const child = spawn(game, [
  '-windowed', '-ForceRes', '-ResX=1920', '-ResY=1200', '-NoSplash', '-RampLabDemoAirport',
  '-RampLabPlaybackSpeed=1', `-abslog=${log}`, `-RampLabScreenshot=${image}`,
  '-RampLabCameraPreset=Follow Vehicle', '-RampLabScreenshotDelaySeconds=72',
  '-RampLabScreenshotSettleSeconds=1.5', '-RampLabHideControlPanel',
], { cwd: path.dirname(game), stdio: 'ignore', windowsHide: true });
let exited = false;
child.on('exit', () => { exited = true; });
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
try {
  const deadline = Date.now() + 240000;
  while (Date.now() < deadline) {
    if (exited) throw new Error('Packaged game exited before the capture completed.');
    let logText = '';
    try { logText = await readFile(log, 'utf8'); } catch {}
    try {
      const info = await stat(image);
      if (info.size > 10000 && logText.includes('Requested Goal 52 reference screenshot:')) break;
    } catch {}
    await sleep(250);
  }
  await sleep(1500);
} finally {
  if (!exited) {
    child.kill();
    await Promise.race([new Promise(resolve => child.once('exit', resolve)), sleep(10000)]);
  }
}
const text = await readFile(log, 'utf8');
if (!text.includes("name='Follow Vehicle'")) throw new Error('Expected camera was not confirmed in the runtime log.');
const png = await readFile(image);
if (png.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a') throw new Error('Runtime did not produce a PNG.');
const fps = [...text.matchAll(/approximate_fps=([0-9.]+)/g)].map(m => Number(m[1]));
const stalls = [...text.matchAll(/frames_over_500ms=([0-9]+)/g)].map(m => Number(m[1]));
const state = text.match(/Goal 52 screenshot state: simulation_seconds=([0-9.]+).*$/m)?.[0] ?? null;
const record = {
  runtime: 'Packaged Win64 Development game',
  package: path.relative(root, packageExe).replaceAll('\\', '/'),
  package_sha256: await sha(packageExe),
  playback_speed: 1,
  camera: 'Follow Vehicle',
  image: path.relative(root, image).replaceAll('\\', '/'),
  image_sha256: await sha(image),
  resolution: `${png.readUInt32BE(16)}x${png.readUInt32BE(20)}`,
  runtime_log: path.relative(root, log).replaceAll('\\', '/'),
  runtime_log_sha256: await sha(log),
  live_simulator_state: state,
  fps_samples: fps,
  sampled_frames_over_500ms: stalls,
  capture_note: 'Supplementary same-camera service view at 1x playback; does not replace the unchanged 12-view acceptance suite.',
};
await writeFile(index, `${JSON.stringify(record, null, 2)}\n`);
console.log(JSON.stringify(record, null, 2));
