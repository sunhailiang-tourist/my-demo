#!/usr/bin/env node
/**
 * 导出举一反三三份 PDF：题目 / 答案 / 思路
 * Usage: node scripts/export-pdf.mjs --record path/to/record.json --outdir workspace/数学/七上/第一单元/260901/举一反三
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, ensureDir } from './lib.mjs';
import { writePdf, buildTypeAnalysis, formatTypeAnalysisBlock } from './pdf-lib.mjs';

function parseArgs(argv) {
  const out = { record: '', outdir: '' };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--record') out.record = argv[++i];
    else if (argv[i] === '--outdir') out.outdir = argv[++i];
  }
  return out;
}

async function main() {
  const args = parseArgs(process.argv);
  if (!args.record || !args.outdir) throw new Error('需要 --record 与 --outdir');

  const recPath = path.isAbsolute(args.record) ? args.record : path.join(ROOT, args.record);
  const outdir = path.isAbsolute(args.outdir) ? args.outdir : path.join(ROOT, args.outdir);
  ensureDir(outdir);

  const rec = JSON.parse(fs.readFileSync(recPath, 'utf8'));
  const variants = rec.variants || [];
  if (variants.length !== 3) throw new Error('variants 必须 3 道');

  const meta = [
    `错题ID: ${rec.id}`,
    `时间: ${rec.created_at}`,
    `年级/单元: ${rec.grade} / ${rec.unit}`,
    `核心考点: ${(rec.core_points || []).join('、')}`,
    `难度: ${rec.difficulty}`,
    '',
    '【原错题】',
    rec.source?.stem || '',
  ];

  const qLines = [
    ...meta,
    '',
    '======== 举一反三（题目）========',
    ...variants.flatMap((v, i) => [
      '',
      `【变式 ${i + 1}】难度${v.difficulty}` +
        (v.exam_tags?.is_zhongkao_real
          ? `｜中考真题｜${v.exam_tags.source_cite || ''}`
          : ''),
      v.stem,
    ]),
  ];

  const aLines = [
    `错题ID: ${rec.id}`,
    '',
    '======== 举一反三（答案）========',
    ...variants.flatMap((v, i) => ['', `【变式 ${i + 1} 答案】`, v.answer]),
  ];

  const typeAnalysis = buildTypeAnalysis(rec);
  const sLines = [
    `错题ID: ${rec.id}`,
    '',
    '======== 举一反三（解题思路 · 中学生版）========',
    formatTypeAnalysisBlock(typeAnalysis),
    '',
    ...variants.flatMap((v, i) => ['', `【变式 ${i + 1} 思路】`, v.solution]),
  ];

  const paths = {
    questions: path.join(outdir, `${rec.id}_题目.pdf`),
    answers: path.join(outdir, `${rec.id}_答案.pdf`),
    solutions: path.join(outdir, `${rec.id}_思路.pdf`),
  };

  await writePdf(paths.questions, '举一反三 · 题目', qLines);
  await writePdf(paths.answers, '举一反三 · 答案', aLines);
  await writePdf(paths.solutions, '举一反三 · 解题思路', sLines);

  console.log(
    JSON.stringify(
      {
        ok: true,
        pdf_paths: {
          questions: path.relative(ROOT, paths.questions),
          answers: path.relative(ROOT, paths.answers),
          solutions: path.relative(ROOT, paths.solutions),
        },
      },
      null,
      2,
    ),
  );
}

main().catch((e) => {
  console.error(String(e?.stack || e));
  process.exit(1);
});
