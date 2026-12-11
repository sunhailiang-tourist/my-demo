#!/usr/bin/env node
/**
 * 为批次回填 source.recognition.assets（PDF/图片绑定），供 R0 原卷识别门禁使用。
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { ROOT } from './lib.mjs';
import { resolveBatchPath, parseBatchArgv } from './resolve-batch.mjs';

function listInput(batchDir) {
  const input = path.join(batchDir, '错题');
  if (!fs.existsSync(input)) return { pdfs: [], images: [] };
  const names = fs.readdirSync(input);
  const pdfs = names
    .filter((n) => n.toLowerCase().endsWith('.pdf') && !n.startsWith('=?'))
    .map((n) => path.join('错题', n));
  const images = names
    .filter((n) => /\.(png|jpe?g|webp|bmp)$/i.test(n))
    .map((n) => path.join('错题', n));
  return { pdfs, images, input };
}

function pickPdf(pdfs, paperHint) {
  const h = String(paperHint || '');
  if (/周末|小测/.test(h)) {
    const hit = pdfs.find((p) => /周末小测/.test(p));
    if (hit) return hit;
  }
  if (/亮点|给力|试卷/.test(h)) {
    const hit = pdfs.find((p) => /亮点给力/.test(p));
    if (hit) return hit;
  }
  return pdfs[0] || '';
}

function guessImage(images, ocrText) {
  const m = String(ocrText || '').match(/image(?:\s+copy(?:\s+\d+)?)?\.png/i);
  if (!m) return '';
  const name = m[0].replace(/\s+/g, ' ');
  const hit = images.find((p) => path.basename(p).toLowerCase() === name.toLowerCase());
  return hit || images.find((p) => path.basename(p).includes(name.replace(/\.png$/i, ''))) || '';
}

function main() {
  const { batch } = parseBatchArgv(process.argv);
  const batchPath = resolveBatchPath(batch);
  const b = JSON.parse(fs.readFileSync(batchPath, 'utf8'));
  const batchDir =
    path.basename(path.dirname(batchPath)) === '举一反三'
      ? path.dirname(path.dirname(batchPath))
      : path.dirname(batchPath);
  const { pdfs, images } = listInput(batchDir);

  // optional inventory
  let inv = [];
  const invPath = path.join(ROOT, '_tmp/pdf260910/inventory/260910_题单.json');
  if (fs.existsSync(invPath)) {
    try {
      inv = JSON.parse(fs.readFileSync(invPath, 'utf8'));
    } catch {
      inv = [];
    }
  }
  const invById = new Map(inv.map((x) => [x.id, x]));

  for (const item of b.items || []) {
    const src = item.source || (item.source = {});
    const meta = invById.get(item.id) || {};
    const assets = [];

    const img = guessImage(images, src.ocr_text);
    if (img) assets.push({ path: img, kind: 'image' });

    for (const ref of src.image_refs || []) {
      assets.push({ path: ref, kind: 'image' });
    }

    if (!assets.length && pdfs.length) {
      const pdf = pickPdf(pdfs, meta.paper || src.ocr_text || '');
      if (pdf) {
        assets.push({ path: pdf, kind: 'pdf', page: null, paper: meta.paper || '' });
      }
    }

    src.recognition = {
      schema: 'juyifan-source-recog/v1',
      assets,
      pending_verify: true,
    };
  }

  fs.writeFileSync(batchPath, JSON.stringify(b, null, 2), 'utf8');

  // 立刻跑识别并写回 alignment
  const py = spawnSync(
    '/tmp/figvenv/bin/python',
    ['scripts/verify-recognition.py', '--batch', batchPath, '--write'],
    { cwd: ROOT, encoding: 'utf8', maxBuffer: 32 * 1024 * 1024 },
  );
  console.log(py.stdout || py.stderr);
  process.exit(py.status ?? 1);
}

main();
