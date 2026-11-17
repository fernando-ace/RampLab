// Capture the unchanged Airport Overview and Equipment Yard views from the
// packaged fit-test build without modifying the shared runtime manifest.
import { createHash } from 'node:crypto';
import { readFile, stat, writeFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const packageExe = process.env.RAMPLAB_GOAL53_PACKAGE
  ? path.resolve(root, process.env.RAMPLAB_GOAL53_PACKAGE)
  : path.join(root, 'unreal/RampLabViewer/Intermediate/goal53-fbo-fit086-package/Windows/RampLabViewer.exe');
const game = path.join(path.dirname(packageExe), 'RampLabViewer/Binaries/Win64/RampLabViewer.exe');
const fullSuite = process.argv.includes('--full');
const normalSpeed = process.argv.includes('--normal-speed');
const stem = process.env.RAMPLAB_GOAL53_CAPTURE_STEM ?? 'goal53-fbo-fit086';
const label = fullSuite ? `${stem}-full-20261117` : `${stem}-20261117`;
const imageDir = path.join(root, 'evidence/goal53/after');
const logDir = path.join(root, 'evidence/goal53/runtime');
const sha = async (file) => createHash('sha256').update(await readFile(file)).digest('hex').toUpperCase();
const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

async function capture(id, camera, delay, playbackSpeed = 10) {
  const image = path.join(imageDir, `${label}-${id}.png`);
  const log = path.join(logDir, `${label}-${id}.log`);
  const child = spawn(game, [
    '-windowed', '-ForceRes', '-ResX=1920', '-ResY=1200', '-NoSplash', '-RampLabDemoAirport',
    `-RampLabPlaybackSpeed=${playbackSpeed}`, `-abslog=${log}`, `-RampLabScreenshot=${image}`,
    `-RampLabCameraPreset=${camera}`, `-RampLabScreenshotDelaySeconds=${delay}`,
    '-RampLabScreenshotSettleSeconds=1.5', '-RampLabHideControlPanel',
    ...(id === 'debug-mode-proof' ? ['-RampLabDebug'] : []),
  ], { cwd: path.dirname(game), stdio: 'ignore', windowsHide: true });
  let exited = false;
  child.on('exit', () => { exited = true; });
  const deadline = Date.now() + Math.max(600000, (delay + 150) * 1000);
  try {
    while (Date.now() < deadline) {
      if (exited) throw new Error(`${id}: packaged game exited before writing capture`);
      let logText = '';
      try { logText = await readFile(log, 'utf8'); } catch {}
      try {
        const imageInfo = await stat(image);
        if (imageInfo.size > 10000 && logText.includes('Requested Goal 52 reference screenshot:')) break;
      } catch {}
      await sleep(250);
    }
    await sleep(5000);
  } finally {
    if (!exited) {
      child.kill();
      await Promise.race([new Promise(resolve => child.once('exit', resolve)), sleep(10000)]);
    }
  }
  const text = await readFile(log, 'utf8');
  if (!text.includes(`name='${camera}'`)) throw new Error(`${id}: expected camera not confirmed`);
  const png = await readFile(image);
  if (png.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a') throw new Error(`${id}: invalid PNG`);
  const fps = [...text.matchAll(/approximate_fps=([0-9.]+)/g)].map(match => Number(match[1]));
  const stalls = [...text.matchAll(/frames_over_500ms=([0-9]+)/g)].map(match => Number(match[1]));
  return {
    id, camera, mode: id === 'debug-mode-proof' ? 'debug' : 'presentation', playback_speed: playbackSpeed,
    image: path.relative(root, image).replaceAll('\\', '/'), image_sha256: await sha(image),
    resolution: `${png.readUInt32BE(16)}x${png.readUInt32BE(20)}`,
    runtime_log: path.relative(root, log).replaceAll('\\', '/'), runtime_log_sha256: await sha(log),
    simulation_state_captured: text.includes('Goal 52 screenshot state:'),
    fps_samples_observed: fps,
    frames_over_500ms_samples: stalls,
  };
}

const sourceCommit = (await (await import('node:child_process')).execFileSync('git', ['rev-parse', 'HEAD'], { cwd: root, encoding: 'utf8' })).trim();
const references = fullSuite ? [
  ['airport-overview', 'Airport Overview', 8],
  ['apron-operation', 'Apron', 7],
  ['active-aircraft-service', 'Follow Vehicle', 5.7],
  ['taxi-operation', 'Follow Aircraft', 24, 20],
  ['runway-environment', 'Runway', 9],
  ['low-angle-aircraft', 'Ramp Level', 6.5],
  ['gse-focused', 'Equipment Yard', 6.5],
  ['gse-fuel-truck-active', 'Follow Vehicle', 5.7],
  ['gse-fuel-truck-follow-side', 'Follow Vehicle', 5.7],
  ['cinematic-hero', 'Cinematic', 6.5],
  ['debug-mode-proof', 'Cinematic', 8],
  ['presentation-mode-proof', 'Cinematic', 8],
] : [
  ['airport-overview', 'Airport Overview', 8],
  ['gse-focused', 'Equipment Yard', 6.5],
];
// Supplementary profile: retain each established simulator-time checkpoint,
// but run the package at 1x to assess normal-operation performance and avoid
// motion smear. The 1x taxi capture waits for the same late taxi state.
const captureReferences = normalSpeed ? references.map(([id, camera, delay, playback = 10]) => [
  id, camera, id === 'taxi-operation' ? 510 : delay * playback, 1,
]) : references;
const views = [];
for (const [id, camera, delay, playback = 10] of captureReferences) {
  views.push(await capture(id, camera, delay, playback));
}
const warm = fullSuite ? await capture('warmed30-airport-overview', 'Airport Overview', 35, normalSpeed ? 1 : 10) : null;
const gameBinary = game;
const packageRoot = path.dirname(path.dirname(path.dirname(gameBinary)));
const packageFiles = [packageExe, gameBinary, ...['RampLabViewer-Windows.pak', 'RampLabViewer-Windows.ucas', 'RampLabViewer-Windows.utoc'].map(name => path.join(packageRoot, 'Content/Paks', name))];
const buildLog = process.env.RAMPLAB_GOAL53_BUILD_LOG
  ? path.resolve(root, process.env.RAMPLAB_GOAL53_BUILD_LOG)
  : path.join(logDir, 'goal53-fbo-fit086-package.log');
const record = {
  capture_profile: normalSpeed ? 'supplementary normal-speed 1x; original views and thresholds unchanged' : 'original accelerated reference profile',
  source_commit: sourceCommit,
  working_tree_build: true,
  runtime: 'Packaged Win64 Development game',
  package: path.relative(root, packageExe).replaceAll('\\', '/'),
  package_files: await Promise.all(packageFiles.map(async file => ({
    path: path.relative(root, file).replaceAll('\\', '/'), bytes: (await stat(file)).size, sha256: await sha(file),
  }))),
  build_log: { path: path.relative(root, buildLog).replaceAll('\\', '/'), sha256: await sha(buildLog) },
  views,
  ...(warm ? { warmed_overview: warm } : {}),
  summary: {
    required_views: fullSuite ? 12 : 2,
    captured_views: views.length,
    all_views_1920x1200: views.every(view => view.resolution === '1920x1200'),
    all_views_have_live_state: views.every(view => view.simulation_state_captured),
    fps_samples: views.flatMap(view => view.fps_samples_observed),
    reference_fps_min: Math.min(...views.flatMap(view => view.fps_samples_observed)),
    reference_fps_max: Math.max(...views.flatMap(view => view.fps_samples_observed)),
    reference_fps_gate_passed: views.flatMap(view => view.fps_samples_observed).every(value => value >= 45),
    warmed_overview_fps_samples: warm?.fps_samples_observed ?? [],
    warmed_overview_fps_gate_passed: Boolean(warm?.fps_samples_observed.length)
      && warm.fps_samples_observed.every(value => value >= 45),
    frames_over_500ms_samples: [...views, ...(warm ? [warm] : [])].flatMap(view => view.frames_over_500ms_samples),
    kauo_status: 'DATA_BLOCKED', zero_spend: true, visual_review_required: true,
  },
};
const index = process.env.RAMPLAB_GOAL53_CAPTURE_INDEX
  ? path.resolve(root, process.env.RAMPLAB_GOAL53_CAPTURE_INDEX)
  : path.join(logDir, fullSuite ? `${stem}-full-capture-index.json` : `${stem}-capture-index.json`);
await writeFile(index, `${JSON.stringify(record, null, 2)}\n`, 'utf8');
console.log(JSON.stringify(record.summary, null, 2));
console.log(index);
