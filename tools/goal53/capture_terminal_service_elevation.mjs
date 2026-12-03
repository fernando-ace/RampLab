// Capture the fixed Airport Overview and Cinematic views from the packaged
// service-elevation build. Camera presets and acceptance thresholds are read
// from the existing project; this is a focused visual review, not a gate pass.
import { createHash } from 'node:crypto';
import { readFile, stat, writeFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const packageExe = path.join(root,
  'unreal/RampLabViewer/Intermediate/goal53-terminal-service-elevation-package/Windows/RampLabViewer.exe');
const game = path.join(path.dirname(packageExe), 'RampLabViewer/Binaries/Win64/RampLabViewer.exe');
const stem = 'goal53-terminal-service-elevation-20261117';
const imageDir = path.join(root, 'evidence/goal53/after');
const logDir = path.join(root, 'evidence/goal53/runtime');
const sha = async (file) => createHash('sha256').update(await readFile(file)).digest('hex').toUpperCase();
const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

async function capture(id, camera, delay) {
  const image = path.join(imageDir, `${stem}-${id}.png`);
  const log = path.join(logDir, `${stem}-${id}.log`);
  const child = spawn(game, [
    '-windowed', '-ForceRes', '-ResX=1920', '-ResY=1200', '-NoSplash', '-RampLabDemoAirport',
    '-RampLabPlaybackSpeed=10', `-abslog=${log}`, `-RampLabScreenshot=${image}`,
    `-RampLabCameraPreset=${camera}`, `-RampLabScreenshotDelaySeconds=${delay}`,
    '-RampLabScreenshotSettleSeconds=1.5', '-RampLabHideControlPanel',
  ], { cwd: path.dirname(game), stdio: 'ignore', windowsHide: true });
  let exited = false;
  child.on('exit', () => { exited = true; });
  try {
    const deadline = Date.now() + 600000;
    while (Date.now() < deadline) {
      if (exited) throw new Error(`${id}: packaged game exited before the capture completed`);
      let output = '';
      try { output = await readFile(log, 'utf8'); } catch {}
      try {
        if ((await stat(image)).size > 10000 && output.includes('Requested Goal 52 reference screenshot:')) break;
      } catch {}
      await sleep(250);
    }
    await sleep(3500);
  } finally {
    if (!exited) {
      child.kill();
      await Promise.race([new Promise(resolve => child.once('exit', resolve)), sleep(10000)]);
    }
  }
  const output = await readFile(log, 'utf8');
  if (!output.includes(`name='${camera}'`) || !output.includes('Goal 52 screenshot state:'))
    throw new Error(`${id}: camera or live simulation state was not confirmed`);
  if (camera === 'Airport Overview' && !output.includes('distance_cm=102000.0 yaw=-36.0 pitch=-47.0'))
    throw new Error('Airport Overview does not match the original committed camera preset');
  const png = await readFile(image);
  if (png.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a') throw new Error(`${id}: invalid PNG`);
  return {
    id, camera, resolution: `${png.readUInt32BE(16)}x${png.readUInt32BE(20)}`,
    image: path.relative(root, image).replaceAll('\\', '/'), image_sha256: await sha(image),
    runtime_log: path.relative(root, log).replaceAll('\\', '/'), runtime_log_sha256: await sha(log),
    fps_samples_observed: [...output.matchAll(/approximate_fps=([0-9.]+)/g)].map(match => Number(match[1])),
    frames_over_500ms_samples: [...output.matchAll(/frames_over_500ms=([0-9]+)/g)].map(match => Number(match[1])),
    simulation_state_captured: true,
  };
}

const views = [
  await capture('airport-overview', 'Airport Overview', 8),
  await capture('cinematic-hero', 'Cinematic', 6.5),
];
const packageFiles = [packageExe, game, ...['RampLabViewer-Windows.pak', 'RampLabViewer-Windows.ucas',
  'RampLabViewer-Windows.utoc'].map(name => path.join(path.dirname(packageExe), 'RampLabViewer', 'Content/Paks', name))];
const record = {
  source_commit: execFileSync('git', ['rev-parse', 'HEAD'], { cwd: root, encoding: 'utf8' }).trim(),
  runtime: 'Packaged Win64 Development game',
  package: path.relative(root, packageExe).replaceAll('\\', '/'),
  package_files: await Promise.all(packageFiles.map(async file => ({
    path: path.relative(root, file).replaceAll('\\', '/'), bytes: (await stat(file)).size, sha256: await sha(file),
  }))),
  build_log: { path: 'evidence/goal53/runtime/goal53-terminal-service-elevation-package.log',
    sha256: await sha(path.join(logDir, 'goal53-terminal-service-elevation-package.log')) },
  views,
  summary: { targeted_visual_review_only: true, all_views_1920x1200: views.every(view => view.resolution === '1920x1200'),
    all_views_have_live_state: views.every(view => view.simulation_state_captured), kauo_status: 'DATA_BLOCKED', zero_spend: true },
};
const index = path.join(logDir, `${stem}-capture-index.json`);
await writeFile(index, `${JSON.stringify(record, null, 2)}\n`, 'utf8');
console.log(JSON.stringify(record.summary, null, 2));
console.log(index);
