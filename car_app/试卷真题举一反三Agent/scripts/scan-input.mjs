#!/usr/bin/env node
/**
 * 扫描 workspace 批次下的「错题」目录（全量，不抽样）
 *
 * 目录约定：
 *   workspace/{学科}/{年级}/{单元}/{日期}/错题/       ← 输入
 *   workspace/{学科}/{年级}/{单元}/{日期}/举一反三/   ← 输出（同级）
 *
 * Usage:
 *   node scripts/scan-input.mjs --dir workspace/数学/七上/第一单元/260901
 *   node scripts/scan-input.mjs --dir workspace/数学/七上/第一单元/260901/错题
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  ROOT,
  WS_INPUT_DIR,
  WS_OUTPUT_DIR,
  resolveWorkspaceBatch,
} from './lib.mjs';

const IMAGE_EXT = new Set(['.jpg', '.jpeg', '.png', '.bmp', '.webp', '.gif']);
const DOC_EXT = new Set(['.pdf', '.txt', '.md', '.docx']);
const SKIP_DIRS = new Set(['_tmp', 'output', WS_OUTPUT_DIR]);

function walk(dir, acc = []) {
  for (const name of fs.readdirSync(dir)) {
    if (name.startsWith('.')) continue;
    const p = path.join(dir, name);
    const st = fs.statSync(p);
    if (st.isDirectory()) {
      if (SKIP_DIRS.has(name)) continue;
      walk(p, acc);
    } else {
      const ext = path.extname(name).toLowerCase();
      if (IMAGE_EXT.has(ext) || DOC_EXT.has(ext)) {
        acc.push({
          abs: p,
          rel: path.relative(ROOT, p),
          name,
          ext,
          kind: IMAGE_EXT.has(ext) ? 'image' : 'doc',
          bytes: st.size,
        });
      }
    }
  }
  return acc;
}

function parseArgs(argv) {
  let dir = '';
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--dir') dir = argv[++i];
  }
  return { dir };
}

function main() {
  const { dir } = parseArgs(process.argv);
  if (!dir) {
    throw new Error(
      '需要 --dir，例如 workspace/数学/七上/第一单元/260901 或 .../260901/错题',
    );
  }

  const batch = resolveWorkspaceBatch(dir);
  const files = walk(batch.input_dir).sort((a, b) => a.rel.localeCompare(b.rel, 'zh'));

  console.log(
    JSON.stringify(
      {
        workspace: {
          subject: batch.subject,
          grade: batch.grade,
          unit: batch.unit,
          date: batch.date,
          batch_dir: batch.batch_dir,
          input_dir: batch.input_rel,
          output_dir: batch.output_rel,
        },
        total: files.length,
        images: files.filter((f) => f.kind === 'image').length,
        docs: files.filter((f) => f.kind === 'doc').length,
        files,
      },
      null,
      2,
    ),
  );
}

main();
