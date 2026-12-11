import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');

const scenes = ['home', 'checkout', 'success', 'order_detail'];

function argValue(name) {
  const i = process.argv.indexOf(name);
  if (i === -1) return undefined;
  return process.argv[i + 1];
}

async function readPng(absPath) {
  const buf = await readFile(absPath);
  return PNG.sync.read(buf);
}

function toPercent(mismatch, total) {
  return total === 0 ? 0 : Number(((mismatch / total) * 100).toFixed(4));
}

async function ensureDir(relPath) {
  await mkdir(path.join(rootDir, relPath), { recursive: true });
}

async function writeJson(relPath, data) {
  await writeFile(path.join(rootDir, relPath), `${JSON.stringify(data, null, 2)}\n`, 'utf8');
}

async function main() {
  const sceneArg = argValue('--scene');
  const targetScenes = sceneArg ? [sceneArg] : scenes;

  await ensureDir('artifacts/visual');
  const generatedAt = new Date().toISOString();

  for (const rawScene of targetScenes) {
    const scene = rawScene === 'orderDetail' ? 'order_detail' : rawScene;
    if (!scenes.includes(scene)) {
      throw new Error(`Unknown scene: ${rawScene}`);
    }

    const webPath = path.join(rootDir, 'artifacts', 'baseline', scene, 'web', 'baseline.png');
    const rnPath = path.join(rootDir, 'artifacts', 'baseline', scene, 'rn', 'baseline.png');
    let web;
    let rn;
    try {
      web = await readPng(webPath);
      rn = await readPng(rnPath);
    } catch {
      await writeJson(`artifacts/visual/${scene}_full_diff.json`, {
        generated_at: generatedAt,
        scene,
        status: 'missing_inputs',
        required_inputs: [
          `artifacts/baseline/${scene}/web/baseline.png`,
          `artifacts/baseline/${scene}/rn/baseline.png`,
        ],
      });
      await writeJson(`artifacts/visual/${scene}_roi_diff.json`, {
        generated_at: generatedAt,
        scene,
        status: 'missing_inputs',
      });
      continue;
    }

    if (web.width !== rn.width || web.height !== rn.height) {
      await writeJson(`artifacts/visual/${scene}_full_diff.json`, {
        generated_at: generatedAt,
        scene,
        status: 'size_mismatch',
        web: { width: web.width, height: web.height },
        rn: { width: rn.width, height: rn.height },
      });
      await writeJson(`artifacts/visual/${scene}_roi_diff.json`, {
        generated_at: generatedAt,
        scene,
        status: 'size_mismatch',
      });
      continue;
    }

    const { width, height } = web;
    const diff = new PNG({ width, height });
    const mismatch = pixelmatch(web.data, rn.data, diff.data, width, height, {
      threshold: 0.1,
    });
    const total = width * height;
    const diffPercent = toPercent(mismatch, total);

    const diffPngPath = path.join(rootDir, 'artifacts', 'visual', `${scene}_diff.png`);
    await writeFile(diffPngPath, PNG.sync.write(diff));

    const payload = {
      generated_at: generatedAt,
      scene,
      width,
      height,
      mismatched_pixels: mismatch,
      total_pixels: total,
      diff_percent: diffPercent,
      diff_image: `artifacts/visual/${scene}_diff.png`,
      status: 'ok',
    };
    await writeJson(`artifacts/visual/${scene}_full_diff.json`, payload);
    // ROI暂以全图指标回填，后续可接独立ROI box配置
    await writeJson(`artifacts/visual/${scene}_roi_diff.json`, {
      ...payload,
      metric_mode: 'full_frame_proxy',
    });
  }

  // eslint-disable-next-line no-console
  console.log(`Visual diff generation completed at ${generatedAt}`);
}

main().catch((err) => {
  // eslint-disable-next-line no-console
  console.error(err.message || err);
  process.exit(1);
});

