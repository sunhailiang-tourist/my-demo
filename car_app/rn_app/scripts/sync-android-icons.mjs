#!/usr/bin/env node
/**
 * 从 assets/icon/jdo.png 生成居中的启动图标，并刷新 android mipmap。
 */
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import jimp from 'jimp-compact';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = path.join(root, 'assets/icon/jdo.png');
const SIZE = 1024;
/** Android adaptive icon 安全区约 66% */
const SAFE_RATIO = 0.66;
const BG = 0x11131aff;

function sh(cmd, args) {
  const r = spawnSync(cmd, args, { cwd: root, stdio: 'inherit' });
  if (r.status !== 0) process.exit(r.status ?? 1);
}

function brightCentroid(image) {
  const { width, height, data } = image.bitmap;
  let sumX = 0;
  let sumY = 0;
  let weight = 0;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const i = (width * y + x) * 4;
      const lum = 0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2];
      if (data[i + 3] < 8 || lum < 24) continue;
      const w = Math.min(255, lum) / 255;
      sumX += x * w;
      sumY += y * w;
      weight += w;
    }
  }
  if (weight === 0) return { x: width / 2, y: height / 2 };
  return { x: sumX / weight, y: sumY / weight };
}

async function buildLogoLayer() {
  const img = await jimp.read(src);
  const side = Math.min(img.bitmap.width, img.bitmap.height);
  const x = Math.floor((img.bitmap.width - side) / 2);
  const y = Math.floor((img.bitmap.height - side) / 2);
  const square = img.clone().crop(x, y, side, side);

  const safe = Math.floor(SIZE * SAFE_RATIO);
  square.scaleToFit(safe, safe);
  return square;
}

async function buildIcon() {
  const logo = await buildLogoLayer();
  const { x: cx, y: cy } = brightCentroid(logo);
  const canvas = new jimp(SIZE, SIZE, BG);
  canvas.composite(logo, Math.round(SIZE / 2 - cx), Math.round(SIZE / 2 - cy));
  return canvas;
}

function knockOutDarkBackground(image, maxLum = 30) {
  const { width, height, data } = image.bitmap;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const i = (width * y + x) * 4;
      const lum = 0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2];
      if (lum <= maxLum) data[i + 3] = 0;
    }
  }
  return image;
}

async function buildAdaptiveForeground() {
  const fg = (await buildIcon()).clone();
  knockOutDarkBackground(fg);
  return fg;
}

async function main() {
  if (!fs.existsSync(src)) {
    console.error('Missing source:', src);
    process.exit(1);
  }

  const icon = await buildIcon();
  const adaptive = await buildAdaptiveForeground();
  await icon.writeAsync(path.join(root, 'assets/icon.png'));
  await adaptive.writeAsync(path.join(root, 'assets/adaptive-icon.png'));

  console.log('Updated assets/icon.png (centered logo)');
  console.log('Updated assets/adaptive-icon.png');
  console.log('Splash: run npm run splash:sync (solid #11131a, no logo)');

  console.log('Running expo prebuild to refresh android mipmap icons…');
  sh('npx', ['expo', 'prebuild', '--platform', 'android', '--no-install']);
  console.log('Done. Uninstall app, then: npm run android');
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
