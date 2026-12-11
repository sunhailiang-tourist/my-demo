#!/usr/bin/env node
/**
 * 从单一批次 JSON 导出三卷 PDF：
 *   每卷 2 份 = 题目 + 答案与思路（表格排版）
 *   共 6 份 PDF
 *
 * Usage:
 *   node scripts/export-batch-pdf.mjs \
 *     --batch workspace/数学/七上/第一单元/260901/举一反三/260901_举一反三.json \
 *     --outdir workspace/数学/七上/第一单元/260901/举一反三
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, ensureDir } from './lib.mjs';
import {
  writePdf,
  writeAnswerSolutionPdf,
  sortItemsByBookOrder,
  buildTypeAnalysis,
  formatZhongkaoFreqLine,
  questionLabel,
} from './pdf-lib.mjs';
import { assertBatchVerified, collectFigureAssets, resolveFigurePath } from './verify-batch.mjs';
import { resolveBatchPath, batchOutdir, parseBatchArgv } from './resolve-batch.mjs';

function parseArgs(argv) {
  const { batch, exportPdf: _ } = parseBatchArgv(argv);
  let outdir = '';
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--outdir') outdir = argv[++i];
  }
  return { batch, outdir };
}

function loadBatch(batchPath) {
  const abs = path.isAbsolute(batchPath) ? batchPath : path.join(ROOT, batchPath);
  if (!fs.existsSync(abs)) throw new Error(`批次 JSON 不存在: ${abs}`);

  const batch = JSON.parse(fs.readFileSync(abs, 'utf8'));
  if (!Array.isArray(batch.items) || batch.items.length === 0) {
    throw new Error('批次 JSON 缺少 items 数组');
  }

  batch.items = sortItemsByBookOrder(batch.items);
  for (const item of batch.items) {
    if (!item.source?.stem) throw new Error(`${item.id || item.book_no} 缺少 source（原题）`);
    if (!Array.isArray(item.variants) || item.variants.length !== 3) {
      throw new Error(`${item.id || item.book_no} variants 必须 3 道`);
    }
  }
  return batch;
}

function buildQuestionBlocks(batch, variantIndex) {
  const blocks = [
    `学科: ${batch.subject}`,
    `年级/单元: ${batch.grade} / ${batch.unit}`,
    `批次: ${batch.batch_dir}`,
    `卷次: 第 ${variantIndex + 1} 卷（各原题「变式 ${variantIndex + 1}」，按题序）`,
    `题量: ${batch.items.length} 题`,
    '',
  ];

  batch.items.forEach((item, idx) => {
    const v = item.variants[variantIndex];
    const label = questionLabel(idx + 1);
    const tag =
      v.exam_tags?.is_zhongkao_real && v.exam_tags?.source_cite
        ? `｜中考真题｜${v.exam_tags.source_cite}`
        : '';
    blocks.push('', `【${label}】难度 ${v.difficulty}${tag}`, v.stem);

    // 附图：保持题目完整性（几何等）
    for (const fig of collectFigureAssets(v)) {
      if (fig.kind === 'ascii') {
        blocks.push({ type: 'ascii', text: String(v.figure_ascii) });
      } else {
        const abs = resolveFigurePath(fig.ref, batch);
        if (abs) blocks.push({ type: 'image', path: abs });
      }
    }
  });

  return blocks;
}

function buildAnswerSolutionSections(batch, variantIndex) {
  return batch.items.map((item, idx) => {
    const v = item.variants[variantIndex];
    const analysis = buildTypeAnalysis(item);
    return {
      heading: `${questionLabel(idx + 1)} · 答案与解析`,
      answer: v.answer,
      corePoints: analysis.core_points,
      zhongkaoFreq: formatZhongkaoFreqLine(analysis),
      solution: v.solution,
    };
  });
}

async function exportBatchPdfs(batch, outdir) {
  ensureDir(outdir);
  const date = batch.date || 'batch';
  const papers = [];

  for (let vi = 0; vi < 3; vi++) {
    const vol = vi + 1;
    const prefix = `${date}_举一反三_卷${vol}`;
    const paths = {
      questions: path.join(outdir, `${prefix}_题目.pdf`),
      answer_solution: path.join(outdir, `${prefix}_答案与思路.pdf`),
    };

    await writePdf(
      paths.questions,
      `举一反三 · 第 ${vol} 卷 · 题目`,
      buildQuestionBlocks(batch, vi),
    );
    await writeAnswerSolutionPdf(
      paths.answer_solution,
      `举一反三 · 第 ${vol} 卷 · 答案与思路`,
      buildAnswerSolutionSections(batch, vi),
    );

    papers.push({
      volume: vol,
      variant_index: vol,
      description: `各原题变式${vol}，共 ${batch.items.length} 题`,
      pdf_paths: {
        questions: path.relative(ROOT, paths.questions),
        answer_solution: path.relative(ROOT, paths.answer_solution),
      },
    });
  }

  batch.pdf_paths = { papers, layout: '三卷×（题目+答案与思路）=6份PDF' };
  batch.updated_at = new Date().toISOString();

  return papers;
}

async function main() {
  const args = parseArgs(process.argv);
  const batchPath = resolveBatchPath(args.batch || undefined);
  const outdir = args.outdir
    ? path.isAbsolute(args.outdir)
      ? args.outdir
      : path.join(ROOT, args.outdir)
    : batchOutdir(batchPath);

  const batch = loadBatch(batchPath);
  const verifyReport = assertBatchVerified(batch, { batchPath, write: true });
  batch.verify = verifyReport;

  const papers = await exportBatchPdfs(batch, outdir);

  fs.writeFileSync(batchPath, JSON.stringify(batch, null, 2), 'utf8');

  console.log(
    JSON.stringify(
      {
        ok: true,
        batch_id: batch.id,
        items: batch.items.length,
        papers,
        batch_json: path.relative(ROOT, batchPath),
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
