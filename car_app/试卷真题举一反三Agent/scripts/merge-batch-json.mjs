#!/usr/bin/env node
/**
 * 将 wb_*.json 合并为单一批次 JSON：每题 source（原题）+ variants（3道举一反三）
 *
 * Usage:
 *   node scripts/merge-batch-json.mjs \
 *     --dir workspace/数学/七上/第一单元/260901/举一反三 \
 *     --out workspace/数学/七上/第一单元/260901/举一反三/260901_举一反三.json
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, ensureDir } from './lib.mjs';
import { sortRecordsByBookOrder, extractBookQuestionNo } from './pdf-lib.mjs';
import { assertBatchVerified } from './verify-batch.mjs';

function parseArgs(argv) {
  const out = { dir: '', outFile: '' };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--dir') out.dir = argv[++i];
    else if (argv[i] === '--out') out.outFile = argv[++i];
  }
  return out;
}

function recordToItem(rec) {
  const bookNo = extractBookQuestionNo(rec.id);
  return {
    id: rec.id,
    book_no: bookNo,
    core_points: rec.core_points || [],
    knowledge_path: rec.knowledge_path || '',
    difficulty: rec.difficulty,
    syllabus_align: rec.syllabus_align || [],
    type_analysis: rec.type_analysis || null,
    error_meta: rec.error_meta || {},
    source: rec.source,
    variants: rec.variants,
    verify: rec.verify,
  };
}

export function mergeRecordsToBatch(records, { date } = {}) {
  const sorted = sortRecordsByBookOrder(records);
  if (sorted.length === 0) throw new Error('无记录可合并');

  const first = sorted[0];
  const batchDate = date || first.batch_dir?.split('/').pop() || 'batch';

  const allPassed = sorted.every((r) => r.verify?.passed === true && (r.verify?.rounds ?? 0) >= 3);

  return {
    id: `batch_${batchDate}`,
    schema_version: '2',
    created_at: first.created_at,
    updated_at: new Date().toISOString(),
    subject: first.subject,
    grade: first.grade,
    unit: first.unit,
    textbook: first.textbook || '',
    batch_dir: first.batch_dir,
    date: batchDate,
    verify: {
      rounds: 3,
      passed: allPassed,
      checked_at: first.verify?.checked_at || first.updated_at,
      notes: '批次内每题均已三轮验算',
    },
    items: sorted.map(recordToItem),
    pdf_paths: null,
  };
}

function loadWbRecords(dir) {
  const abs = path.isAbsolute(dir) ? dir : path.join(ROOT, dir);
  const files = fs
    .readdirSync(abs)
    .filter((n) => /^wb_.+\.json$/.test(n))
    .map((n) => path.join(abs, n));
  const records = files.map((f) => JSON.parse(fs.readFileSync(f, 'utf8')));
  for (const rec of records) {
    if (!rec.source?.stem) throw new Error(`${rec.id} 缺少 source.stem`);
    if (!Array.isArray(rec.variants) || rec.variants.length !== 3) {
      throw new Error(`${rec.id} variants 必须 3 道`);
    }
  }
  return records;
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.dir || !args.outFile) throw new Error('需要 --dir 与 --out');

  const records = loadWbRecords(args.dir);
  const date = path.basename(args.outFile).replace(/_举一反三\.json$/, '') || undefined;
  const batch = mergeRecordsToBatch(records, { date });

  const outPath = path.isAbsolute(args.outFile) ? args.outFile : path.join(ROOT, args.outFile);
  ensureDir(path.dirname(outPath));
  fs.writeFileSync(outPath, JSON.stringify(batch, null, 2), 'utf8');

  const verified = JSON.parse(fs.readFileSync(outPath, 'utf8'));
  const verifyReport = assertBatchVerified(verified, { batchPath: outPath, write: true });
  verified.verify = verifyReport;
  fs.writeFileSync(outPath, JSON.stringify(verified, null, 2), 'utf8');

  console.log(
    JSON.stringify(
      {
        ok: true,
        id: verified.id,
        items: verified.items.length,
        out: path.relative(ROOT, outPath),
      },
      null,
      2,
    ),
  );
}

main();
