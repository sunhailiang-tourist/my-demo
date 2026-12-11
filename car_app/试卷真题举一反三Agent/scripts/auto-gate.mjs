#!/usr/bin/env node
/**
 * 出题自动门禁：自动识别批次 → R1–R10 全量校验 → 打印结论
 * 可选 --export 同步导出 PDF
 *
 * Usage:
 *   npm run gate
 *   npm run gate -- --batch workspace/.../260910_举一反三.json
 *   npm run finalize          # gate + 导出 PDF
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { ROOT } from './lib.mjs';
import { resolveBatchPath, batchOutdir, parseBatchArgv } from './resolve-batch.mjs';
import { verifyBatch } from './verify-batch.mjs';

const GATE_LOCK = path.join(ROOT, '.gate.lock');

async function withGateLock(fn) {
  fs.writeFileSync(GATE_LOCK, String(process.pid), 'utf8');
  try {
    return await fn();
  } finally {
    try {
      fs.unlinkSync(GATE_LOCK);
    } catch {
      /* ignore */
    }
  }
}

function printConclusion({ ok, batchPath, report, exported }) {
  const rel = path.relative(ROOT, batchPath);
  const lines = [];
  lines.push('');
  lines.push('════════ 举一反三自动校验结论 ════════');
  lines.push(`批次: ${rel}`);
  lines.push(`结果: ${ok ? '✅ 通过（可交付）' : '❌ 未通过（禁止交付）'}`);
  lines.push(`门禁轮次: ${report?.internal_rounds ?? '?'}`);
  if (report?.difficulty_summary) {
    const d = report.difficulty_summary;
    lines.push(`难度: 持平 ${d.same} / 升级 ${d.upgraded}`);
  }
  if (report?.round_details?.length) {
    for (const r of report.round_details) {
      const mark = r.error_count === 0 ? 'OK' : `FAIL×${r.error_count}`;
      lines.push(`  R${r.round} ${r.name}: ${mark}`);
    }
  }
  if (!ok && report?.errors?.length) {
    lines.push('失败项:');
    report.errors.slice(0, 30).forEach((e, i) => lines.push(`  ${i + 1}. ${e}`));
    if (report.errors.length > 30) lines.push(`  …另有 ${report.errors.length - 30} 项`);
  }
  if (exported) {
    lines.push(`PDF: ${exported.ok ? '已导出' : '导出跳过/失败'} ${exported.note || ''}`);
  }
  lines.push('════════════════════════════════════');
  lines.push('');
  const text = lines.join('\n');
  console.log(text);
  // 机器可读摘要
  console.log(
    JSON.stringify(
      {
        ok,
        batch: rel,
        conclusion: ok ? 'PASS_DELIVERABLE' : 'FAIL_BLOCKED',
        errors: report?.errors || [],
        notes: report?.notes || '',
        exported: exported || null,
      },
      null,
      2,
    ),
  );
}

async function maybeExport(batchPath, outdir) {
  const proc = spawnSync(
    process.execPath,
    [
      path.join(ROOT, 'scripts/export-batch-pdf.mjs'),
      '--batch',
      batchPath,
      '--outdir',
      outdir,
    ],
    { cwd: ROOT, encoding: 'utf8' },
  );
  if (proc.status !== 0) {
    return { ok: false, note: (proc.stderr || proc.stdout || '').slice(0, 400) };
  }
  try {
    const j = JSON.parse(proc.stdout || '{}');
    return { ok: !!j.ok, note: j.batch_json || '', papers: j.papers };
  } catch {
    return { ok: proc.status === 0, note: 'exported' };
  }
}

async function main() {
  const args = parseBatchArgv(process.argv);
  const doExport =
    args.exportPdf ||
    process.argv.includes('--finalize') ||
    process.env.JUYIFANSAN_AUTO_EXPORT === '1';

  let batchPath;
  try {
    batchPath = resolveBatchPath(args.batch);
  } catch (e) {
    console.error(String(e.message || e));
    printConclusion({
      ok: false,
      batchPath: args.batch || '(未识别)',
      report: { internal_rounds: 0, errors: [String(e.message || e)], notes: '批次识别失败' },
    });
    process.exit(1);
  }

  const exitCode = await withGateLock(async () => {
    const raw = fs.readFileSync(batchPath, 'utf8');
    const batch = JSON.parse(raw);
    // 废止 e2e_pdf_pending 逃生
    if (batch.e2e_pdf_pending != null) delete batch.e2e_pdf_pending;

    // 阶段1：内容门禁（无 PDF 时可延后；已有 PDF 仍硬检）
    let { passed, report } = verifyBatch(batch, {
      batchPath,
      write: true,
      requirePdf: false,
    });
    batch.verify = report;
    if (batch.e2e_pdf_pending != null) delete batch.e2e_pdf_pending;
    fs.writeFileSync(batchPath, JSON.stringify(batch, null, 2), 'utf8');

    const conclusionPath = batchPath.replace(/\.json$/, '.gate-conclusion.json');
    const conclusion = {
      ok: passed,
      conclusion: passed ? 'PASS_DELIVERABLE' : 'FAIL_BLOCKED',
      batch: path.relative(ROOT, batchPath),
      checked_at: new Date().toISOString(),
      errors: report.errors || [],
      notes: report.notes || '',
      round_details: report.round_details || [],
    };

    let exported = null;
    if (doExport) {
      if (!passed) {
        exported = { ok: false, note: '内容门禁未通过，已跳过导出' };
        conclusion.ok = false;
        conclusion.conclusion = 'FAIL_BLOCKED';
      } else {
        exported = await maybeExport(batchPath, batchOutdir(batchPath));
        conclusion.exported = exported;
        if (!exported.ok) {
          passed = false;
          conclusion.ok = false;
          conclusion.conclusion = 'FAIL_BLOCKED';
          conclusion.errors = [...(conclusion.errors || []), `PDF 导出失败: ${exported.note || ''}`];
        } else {
          // 阶段2：导出后 PDF 硬检（R7/R9 不可逃）
          const batch2 = JSON.parse(fs.readFileSync(batchPath, 'utf8'));
          if (batch2.e2e_pdf_pending != null) delete batch2.e2e_pdf_pending;
          const pdfPass = verifyBatch(batch2, {
            batchPath,
            write: false,
            requirePdf: true,
          });
          batch2.verify = pdfPass.report;
          fs.writeFileSync(batchPath, JSON.stringify(batch2, null, 2), 'utf8');
          passed = pdfPass.passed;
          report = pdfPass.report;
          conclusion.ok = passed;
          conclusion.conclusion = passed ? 'PASS_DELIVERABLE' : 'FAIL_BLOCKED';
          conclusion.errors = report.errors || [];
          conclusion.notes = report.notes || '';
          conclusion.round_details = report.round_details || [];
          conclusion.pdf_hard_check = true;
        }
      }
    }

    fs.writeFileSync(conclusionPath, JSON.stringify(conclusion, null, 2), 'utf8');
    printConclusion({ ok: passed, batchPath, report, exported });
    return passed ? 0 : 1;
  });
  process.exit(exitCode);
}

const isMain =
  process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1]);
if (isMain) {
  main().catch((e) => {
    console.error(String(e?.stack || e));
    process.exit(1);
  });
}