import { mkdir, writeFile, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');

const screens = ['home', 'checkout', 'success', 'order_detail'];
const nowIso = new Date().toISOString();

async function ensureDir(relDir) {
  await mkdir(path.join(rootDir, relDir), { recursive: true });
}

async function writeJson(relPath, data) {
  await writeFile(path.join(rootDir, relPath), `${JSON.stringify(data, null, 2)}\n`, 'utf8');
}

async function writeText(relPath, text) {
  await writeFile(path.join(rootDir, relPath), `${text}\n`, 'utf8');
}

async function updateGateManifestTimestamp() {
  const manifestPath = path.join(rootDir, 'artifacts/index/gate_manifest.json');
  const raw = await readFile(manifestPath, 'utf8');
  const manifest = JSON.parse(raw);
  manifest.generated_at = nowIso;
  await writeFile(manifestPath, `${JSON.stringify(manifest, null, 2)}\n`, 'utf8');
}

async function main() {
  await ensureDir('artifacts/index');
  await ensureDir('artifacts/visual');
  await ensureDir('artifacts/animation');
  await ensureDir('artifacts/fallback');
  await ensureDir('artifacts/tests');
  await ensureDir('artifacts/reports');
  await ensureDir('artifacts/baseline');

  for (const screen of screens) {
    await ensureDir(`artifacts/baseline/${screen}`);
    await ensureDir(`artifacts/baseline/${screen}/web`);
    await ensureDir(`artifacts/baseline/${screen}/rn`);
    await writeJson(`artifacts/baseline/${screen}/states.json`, {
      generated_at: nowIso,
      seed_profile: process.env.EXPO_PUBLIC_SEED_PROFILE || 'seed_v1',
      capture_scene: screen,
      note: 'Populate with actual deterministic state payload during capture pipeline.',
    });
    await writeJson(`artifacts/baseline/${screen}/states.web.json`, {
      generated_at: nowIso,
      platform: 'web',
      image_path: `artifacts/baseline/${screen}/web/baseline.png`,
      status: 'placeholder',
    });
    await writeJson(`artifacts/baseline/${screen}/states.rn.json`, {
      generated_at: nowIso,
      platform: 'rn',
      image_path: `artifacts/baseline/${screen}/rn/baseline.png`,
      status: 'placeholder',
    });
    await writeText(
      `artifacts/baseline/${screen}/notes.md`,
      `# ${screen}\n\n` +
        `Image naming contract:\n` +
        `- web: artifacts/baseline/${screen}/web/baseline.png\n` +
        `- rn: artifacts/baseline/${screen}/rn/baseline.png\n\n` +
        `Generated placeholder. Replace with baseline capture notes.`,
    );
    await writeText(
      `artifacts/visual/${screen}_roi_diff.json`,
      JSON.stringify({
        generated_at: nowIso,
        screen,
        metric: 'roi_diff_percent',
        value: null,
        status: 'placeholder',
      }, null, 2),
    );
    await writeText(
      `artifacts/visual/${screen}_full_diff.json`,
      JSON.stringify({
        generated_at: nowIso,
        screen,
        metric: 'full_frame_diff_percent',
        value: null,
        status: 'placeholder',
      }, null, 2),
    );
  }

  await writeJson('artifacts/animation/success_timeline.json', {
    generated_at: nowIso,
    source: 'runtime trace (EXPO_PUBLIC_ANIM_TRACE=true)',
    events: [],
    status: 'placeholder',
  });

  await writeJson('artifacts/fallback/screen_flag_matrix.json', {
    generated_at: nowIso,
    flags: {},
    paths_verified: [],
    status: 'placeholder',
  });

  await writeJson('artifacts/reports/domain_state_trace.json', {
    generated_at: nowIso,
    entries: [],
    status: 'placeholder',
  });

  await writeText('artifacts/tests/domain_integrity.xml', '<testsuite name="domain_integrity"></testsuite>');
  await writeText('artifacts/tests/flow_transitions.xml', '<testsuite name="flow_transitions"></testsuite>');

  await updateGateManifestTimestamp();
  // eslint-disable-next-line no-console
  console.log(`Artifacts scaffold generated at ${nowIso}`);
}

main().catch((error) => {
  // eslint-disable-next-line no-console
  console.error(error);
  process.exit(1);
});

