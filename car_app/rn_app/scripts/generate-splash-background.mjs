#!/usr/bin/env node
/**
 * 生成与 JS loading 根背景一致的纯色 splash-icon（供 Expo 资源管线使用，无居中 Logo）。
 */
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import jimp from 'jimp-compact';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const out = path.join(root, 'assets/splash-icon.png');
const BG = 0x11131aff;
const SIZE = 64;

async function main() {
  const img = new jimp(SIZE, SIZE, BG);
  await img.writeAsync(out);
  console.log('Wrote', out, `(${SIZE}x${SIZE} #11131a, no logo)`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
