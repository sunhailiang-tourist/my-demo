/**
 * R8+R9 论文级门禁：附图测量反证 + PDF 逐页光栅审稿
 */
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { ROOT } from './lib.mjs';

function runPy(script, absBatch, extraArgs = []) {
  const args = [script, '--batch', absBatch, ...extraArgs];
  const pys = ['/tmp/figvenv/bin/python', 'python3'];
  let last = null;
  for (const py of pys) {
    const proc = spawnSync(py, args, { cwd: ROOT, encoding: 'utf8', maxBuffer: 20 * 1024 * 1024 });
    last = proc;
    try {
      const j = JSON.parse(proc.stdout || '{}');
      return { proc, json: j };
    } catch {
      continue;
    }
  }
  return { proc: last, json: null };
}

export function roundPaperLevel(batch, batchPath, { requirePdf = true } = {}) {
  const errors = [];
  const checks = [];
  const absBatch = path.isAbsolute(batchPath) ? batchPath : path.join(ROOT, batchPath);

  const r8 = runPy('scripts/measure-figure.py', absBatch);
  if (!r8.json) {
    errors.push(
      `[R8·测量] 输出无法解析: ${(r8.proc?.stderr || r8.proc?.stdout || '').slice(0, 300)}`,
    );
  } else if (!r8.json.ok) {
    errors.push(...(r8.json.errors || ['measure failed']).map((e) => `[R8·测量] ${e}`));
  } else {
    checks.push({ type: 'r8_measure', measured_blocks: r8.json.measured_blocks });
  }

  const r9Extra = requirePdf ? [] : ['--allow-missing'];
  const r9 = runPy('scripts/verify-pdf-pages.py', absBatch, r9Extra);
  if (!r9.json) {
    errors.push(
      `[R9·PDF审页] 输出无法解析: ${(r9.proc?.stderr || r9.proc?.stdout || '').slice(0, 300)}`,
    );
  } else if (r9.json.skipped) {
    checks.push({ type: 'r9_pdf_skipped', reason: r9.json.reason });
  } else if (!r9.json.ok) {
    errors.push(...(r9.json.errors || ['pdf audit failed']).map((e) => `[R9·PDF审页] ${e}`));
  } else {
    checks.push({ type: 'r9_pdf_pages', pdfs_checked: r9.json.pdfs_checked });
  }

  return { errors, checks };
}
