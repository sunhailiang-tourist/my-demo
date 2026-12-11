#!/usr/bin/env node
/**
 * 查询错题本
 * Usage:
 *   node scripts/wrongbook-query.mjs
 *   node scripts/wrongbook-query.mjs --unit 数学第一单元
 *   node scripts/wrongbook-query.mjs --date 2026-09-01
 *   node scripts/wrongbook-query.mjs --zhongkao
 *   node scripts/wrongbook-query.mjs --unmastered
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';

const KB = path.join(ROOT, '_kb', 'wrongbook.jsonl');

function parseArgs(argv) {
  const out = { unit: '', date: '', zhongkao: false, unmastered: false, point: '' };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--unit') out.unit = argv[++i];
    else if (a === '--date') out.date = argv[++i];
    else if (a === '--point') out.point = argv[++i];
    else if (a === '--zhongkao') out.zhongkao = true;
    else if (a === '--unmastered') out.unmastered = true;
  }
  return out;
}

function loadAll() {
  if (!fs.existsSync(KB)) return [];
  return fs
    .readFileSync(KB, 'utf8')
    .split('\n')
    .filter(Boolean)
    .map((line) => JSON.parse(line));
}

function main() {
  const args = parseArgs(process.argv);
  let rows = loadAll();
  if (args.unit) rows = rows.filter((r) => r.unit === args.unit);
  if (args.date) rows = rows.filter((r) => String(r.created_at || '').startsWith(args.date));
  if (args.point) {
    rows = rows.filter((r) => (r.core_points || []).some((p) => String(p).includes(args.point)));
  }
  if (args.zhongkao) {
    rows = rows.filter(
      (r) =>
        r.exam_tags?.is_zhongkao_real ||
        (r.variants || []).some((v) => v.exam_tags?.is_zhongkao_real),
    );
  }
  if (args.unmastered) {
    rows = rows.filter((r) => r.review?.mastered !== true);
  }

  console.log(
    JSON.stringify(
      {
        total: rows.length,
        path: KB,
        items: rows.map((r) => ({
          id: r.id,
          created_at: r.created_at,
          grade: r.grade,
          unit: r.unit,
          core_points: r.core_points,
          difficulty: r.difficulty,
          variants: (r.variants || []).length,
          mastered: r.review?.mastered ?? false,
          status: r.status,
        })),
      },
      null,
      2,
    ),
  );
}

main();
