import { createHash } from 'node:crypto';
import { readFile, stat, unlink, writeFile } from 'node:fs/promises';
import { spawn, execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const packageExe = path.join(root,
  'unreal/RampLabViewer/Intermediate/goal53-trailer-wheel-package/Windows/RampLabViewer.exe');
const game = path.join(path.dirname(packageExe), 'RampLabViewer/Binaries/Win64/RampLabViewer.exe');
const stem = 'goal53-trailer-wheel-20261117-gse-focused';
const image = path.join(root, 'evidence/goal53/after', `${stem}.png`);
const log = path.join(root, 'evidence/goal53/runtime', `${stem}.log`);
const indexPath = path.join(root, 'evidence/goal53/runtime', `${stem}-index.json`);
const sha = async file => createHash('sha256').update(await readFile(file)).digest('hex').toUpperCase();
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
for (const file of [image, log]) {
  try { await unlink(file); } catch (error) { if (error.code !== 'ENOENT') throw error; }
}

const child = spawn(game, [
  '-windowed', '-ForceRes', '-ResX=1920', '-ResY=1200', '-NoSplash', '-RampLabDemoAirport',
  '-RampLabPlaybackSpeed=1', `-abslog=${log}`, `-RampLabScreenshot=${image}`,
  '-RampLabCameraPreset=Equipment Yard', '-RampLabScreenshotDelaySeconds=65.5',
  '-RampLabScreenshotSettleSeconds=1.5', '-RampLabHideControlPanel',
], { cwd: path.dirname(game), stdio: 'ignore', windowsHide: true });
let exited = false;
child.on('exit', () => { exited = true; });
const deadline = Date.now() + 600000;
try {
  while (Date.now() < deadline) {
    if (exited) throw new Error('Packaged game exited before writing the Equipment Yard capture');
    let text = '';
    try { text = await readFile(log, 'utf8'); } catch {}
    try {
      if ((await stat(image)).size > 10000 && text.includes('Requested Goal 52 reference screenshot:')) break;
    } catch {}
    await sleep(250);
  }
  await sleep(2500);
} finally {
  if (!exited) {
    child.kill();
    await Promise.race([new Promise(resolve => child.once('exit', resolve)), sleep(10000)]);
  }
}

const runtimeLog = await readFile(log, 'utf8');
if (!runtimeLog.includes("name='Equipment Yard'")) throw new Error('Runtime did not confirm the unchanged Equipment Yard preset');
const png = await readFile(image);
if (png.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a') throw new Error('Runtime output is not a PNG');
const fps = [...runtimeLog.matchAll(/approximate_fps=([0-9.]+)/g)].map(match => Number(match[1]));
const stalls = [...runtimeLog.matchAll(/frames_over_500ms=([0-9]+)/g)].map(match => Number(match[1]));
const archiveFiles = [
  path.join(path.dirname(packageExe), 'RampLabViewer/Binaries/Win64/RampLabViewer.exe'),
  path.join(path.dirname(packageExe), 'RampLabViewer/Content/Paks/RampLabViewer-Windows.pak'),
  path.join(path.dirname(packageExe), 'RampLabViewer/Content/Paks/RampLabViewer-Windows.ucas'),
  path.join(path.dirname(packageExe), 'RampLabViewer/Content/Paks/RampLabViewer-Windows.utoc'),
];
const packageFiles = [];
for (const file of [packageExe, ...archiveFiles]) {
  packageFiles.push({
    path: path.relative(root, file).replaceAll('\\', '/'),
    bytes: (await stat(file)).size,
    sha256: await sha(file),
  });
}
const result = {
  capture_profile: 'supplementary packaged 1x Equipment Yard spotcheck; original camera preset and gates unchanged',
  source_commit: execFileSync('git', ['rev-parse', 'HEAD'], { cwd: root, encoding: 'utf8' }).trim(),
  working_tree_build: true,
  camera: 'Equipment Yard',
  playback_speed: 1,
  runtime: 'Packaged Win64 Development game',
  package_files: packageFiles,
  package_log: {
    path: 'evidence/goal53/runtime/goal53-trailer-wheel-package.log',
    sha256: await sha(path.join(root, 'evidence/goal53/runtime/goal53-trailer-wheel-package.log')),
  },
  image: path.relative(root, image).replaceAll('\\', '/'),
  image_sha256: await sha(image),
  resolution: `${png.readUInt32BE(16)}x${png.readUInt32BE(20)}`,
  runtime_log: path.relative(root, log).replaceAll('\\', '/'),
  runtime_log_sha256: await sha(log),
  simulation_state_captured: runtimeLog.includes('Goal 52 screenshot state:'),
  fps_samples_observed: fps,
  frames_over_500ms_samples: stalls,
  summary: {
    required_views: 1,
    captured_views: 1,
    all_views_1920x1200: png.readUInt32BE(16) === 1920 && png.readUInt32BE(20) === 1200,
    all_views_have_live_state: runtimeLog.includes('Goal 52 screenshot state:'),
    reference_fps_min: fps.length ? Math.min(...fps) : null,
    reference_fps_max: fps.length ? Math.max(...fps) : null,
    reference_fps_gate_for_spotcheck_only: fps.length > 0 && fps.every(value => value >= 45),
    sampled_frames_over_500ms: stalls,
    kauo_status: 'DATA_BLOCKED',
    zero_spend: true,
    visual_review_required: true,
    full_goal53_acceptance: false,
  },
};
await writeFile(indexPath, `${JSON.stringify(result, null, 2)}\n`);
console.log(JSON.stringify(result, null, 2));
