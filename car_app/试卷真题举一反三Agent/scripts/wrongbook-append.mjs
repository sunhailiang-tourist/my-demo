#!/usr/bin/env node
/**
 * 增量追加错题本 JSONL
 * Usage: node scripts/wrongbook-append.mjs --file path/to/record.json
 *    or: cat record.json | node scripts/wrongbook-append.mjs
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, ensureDir } from './lib.mjs';

const KB = path.join(ROOT, '_kb', 'wrongbook.jsonl');

function parseArgs(argv) {
  let file = '';
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--file') file = argv[++i];
  }
  return { file };
}

function validateItem(item, prefix = '') {
  const errors = [];
  const p = prefix ? `${prefix}.` : '';
  if (!item.source?.stem) errors.push(`${p}缺少 source.stem（原题）`);
  if (!Array.isArray(item.variants) || item.variants.length !== 3) {
    errors.push(`${p}variants 必须恰好 3 道`);
  } else {
    const batchVerifyOk = item.verify?.rounds >= 3 && item.verify?.passed === true;
    item.variants.forEach((v, i) => {
      if (!v.stem || !v.answer || !v.solution) {
        errors.push(`${p}variants[${i}] 缺少 stem/answer/solution`);
      }
      if (!batchVerifyOk && (v.verify_rounds ?? 0) < 3) {
        errors.push(`${p}variants[${i}] verify_rounds 必须 ≥ 3`);
      }
    });
  }
  return errors;
}

function validate(rec) {
  // 批次 JSON schema v2
  if (rec.schema_version === '2' || Array.isArray(rec.items)) {
    const errors = [];
    if (!rec.id) errors.push('缺少 id');
    if (!rec.subject) errors.push('缺少 subject');
    if (!rec.grade) errors.push('缺少 grade');
    if (!rec.unit) errors.push('缺少 unit');
    if (!Array.isArray(rec.items) || rec.items.length === 0) errors.push('缺少 items');
    else rec.items.forEach((item, i) => errors.push(...validateItem(item, `items[${i}]`)));
    if (!rec.verify || rec.verify.rounds < 3 || rec.verify.passed !== true) {
      errors.push('verify 必须 rounds≥3 且 passed=true 才能入库');
    }
    return errors;
  }

  // 兼容旧单题 JSON
  const errors = [];
  if (!rec.id) errors.push('缺少 id');
  if (!rec.created_at) errors.push('缺少 created_at');
  if (!rec.subject) errors.push('缺少 subject');
  if (!rec.grade) errors.push('缺少 grade');
  if (!rec.unit) errors.push('缺少 unit');
  if (!Array.isArray(rec.core_points) || rec.core_points.length === 0) {
    errors.push('缺少 core_points');
  }
  errors.push(...validateItem(rec, ''));
  if (!rec.verify || rec.verify.rounds < 3 || rec.verify.passed !== true) {
    errors.push('verify 必须 rounds≥3 且 passed=true 才能入库');
  }
  return errors;
}

function appendRecords(rec) {
  ensureDir(path.dirname(KB));
  if (rec.schema_version === '2' || Array.isArray(rec.items)) {
    const lines = rec.items.map((item) =>
      JSON.stringify({
        ...item,
        batch_id: rec.id,
        subject: rec.subject,
        grade: rec.grade,
        unit: rec.unit,
        batch_dir: rec.batch_dir,
        created_at: rec.created_at,
        verify: item.verify || rec.verify,
        status: 'active',
      }),
    );
    fs.appendFileSync(KB, lines.join('\n') + '\n', 'utf8');
    return { appended: rec.id, count: rec.items.length };
  }
  fs.appendFileSync(KB, JSON.stringify(rec) + '\n', 'utf8');
  return { appended: rec.id, count: 1 };
}

function readStdin() {
  return new Promise((resolve, reject) => {
    let data = '';
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', (c) => (data += c));
    process.stdin.on('end', () => resolve(data));
    process.stdin.on('error', reject);
    if (process.stdin.isTTY) resolve('');
  });
}

async function main() {
  const { file } = parseArgs(process.argv);
  let raw = '';
  if (file) {
    const abs = path.isAbsolute(file) ? file : path.join(ROOT, file);
    raw = fs.readFileSync(abs, 'utf8');
  } else {
    raw = await readStdin();
  }
  if (!raw.trim()) throw new Error('无输入记录');

  const rec = JSON.parse(raw);
  const errors = validate(rec);
  if (errors.length) {
    console.error(JSON.stringify({ ok: false, errors }, null, 2));
    process.exit(1);
  }

  ensureDir(path.dirname(KB));
  const result = appendRecords(rec);
  console.log(JSON.stringify({ ok: true, ...result, path: KB }));
}

main().catch((e) => {
  console.error(String(e?.stack || e));
  process.exit(1);
});
