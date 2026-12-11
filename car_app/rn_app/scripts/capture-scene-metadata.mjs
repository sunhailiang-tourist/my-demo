import { access, copyFile, mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');

function argValue(name) {
  const i = process.argv.indexOf(name);
  if (i === -1) return undefined;
  return process.argv[i + 1];
}

function normalizeScene(value) {
  const v = (value ?? '').trim();
  if (v === 'home' || v === 'checkout' || v === 'success' || v === 'order_detail') return v;
  if (v === 'orderDetail') return 'order_detail';
  return null;
}

async function exists(filePath) {
  try {
    await access(filePath);
    return true;
  } catch {
    return false;
  }
}

async function main() {
  const platform = (argValue('--platform') ?? '').trim();
  const scene = normalizeScene(argValue('--scene'));
  const imagePathArg = argValue('--image');

  if ((platform !== 'web' && platform !== 'rn') || !scene) {
    throw new Error(
      'Usage: node scripts/capture-scene-metadata.mjs --platform <web|rn> --scene <home|checkout|success|order_detail> [--image /abs/path/to.png]',
    );
  }

  const targetDir = path.join(rootDir, 'artifacts', 'baseline', scene, platform);
  await mkdir(targetDir, { recursive: true });

  const targetImage = path.join(targetDir, 'baseline.png');
  if (imagePathArg) {
    const sourceAbs = path.isAbsolute(imagePathArg)
      ? imagePathArg
      : path.resolve(process.cwd(), imagePathArg);
    if (!(await exists(sourceAbs))) {
      throw new Error(`Image not found: ${sourceAbs}`);
    }
    await copyFile(sourceAbs, targetImage);
  }

  const statePath = path.join(rootDir, 'artifacts', 'baseline', scene, `states.${platform}.json`);
  const state = {
    generated_at: new Date().toISOString(),
    platform,
    seed_profile: process.env.EXPO_PUBLIC_SEED_PROFILE ?? process.env.VITE_SEED_PROFILE ?? 'seed_v1',
    capture_scene: scene,
    capture_env: {
      expo_capture_scene: process.env.EXPO_PUBLIC_CAPTURE_SCENE ?? null,
      vite_capture_scene: process.env.VITE_CAPTURE_SCENE ?? null,
    },
    image_path: `artifacts/baseline/${scene}/${platform}/baseline.png`,
    image_exists: await exists(targetImage),
  };
  await writeFile(statePath, `${JSON.stringify(state, null, 2)}\n`, 'utf8');

  const manifestPath = path.join(rootDir, 'artifacts', 'index', 'gate_manifest.json');
  if (await exists(manifestPath)) {
    const raw = await readFile(manifestPath, 'utf8');
    const manifest = JSON.parse(raw);
    manifest.generated_at = new Date().toISOString();
    await writeFile(manifestPath, `${JSON.stringify(manifest, null, 2)}\n`, 'utf8');
  }

  // eslint-disable-next-line no-console
  console.log(
    JSON.stringify(
      {
        ok: true,
        platform,
        scene,
        image_written: await exists(targetImage),
        state_path: `artifacts/baseline/${scene}/states.${platform}.json`,
      },
      null,
      2,
    ),
  );
}

main().catch((err) => {
  // eslint-disable-next-line no-console
  console.error(err.message || err);
  process.exit(1);
});

