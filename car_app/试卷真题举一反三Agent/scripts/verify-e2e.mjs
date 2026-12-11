/**
 * 一步到位 E2E 门禁：QA-IR ↔ 题干 ↔ 答案 ↔ 视觉 ↔ PDF 成稿
 * 策略：FormalAnalyticGeo（形式化IR→渲染→质检）+ DiagramIR（IR 确定性校验）
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { ROOT } from './lib.mjs';
import { auditBatchQaIr, auditPdfDeliverables, QA_IR_SCHEMA } from './qa-ir.mjs';

const PIPELINE =
  'qa_ir→stem/answer一致性→visual.must_labels→IR渲染→figure硬检→math(R5)→pdf成稿|FormalAnalyticGeo+DiagramIR';

function runRender(absBatch, write) {
  const args = ['scripts/render-from-ir.py', '--batch', absBatch];
  if (write) args.push('--write');
  // 优先带 Pillow 的 venv
  const candidates = ['/tmp/figvenv/bin/python', 'python3'];
  let last = null;
  for (const py of candidates) {
    const rend = spawnSync(py, args, { cwd: ROOT, encoding: 'utf8' });
    last = rend;
    try {
      const j = JSON.parse(rend.stdout || '{}');
      if (j && (j.ok === true || Array.isArray(j.rendered))) return { proc: rend, json: j };
      if (j && j.ok === false && String(j.errors || '').includes('Pillow')) continue;
      return { proc: rend, json: j };
    } catch {
      continue;
    }
  }
  return { proc: last, json: null };
}

export function roundE2EOneShot(batch, batchPath, { write = false, requirePdf = true } = {}) {
  const errors = [];
  const checks = [];
  const absBatch = path.isAbsolute(batchPath) ? batchPath : path.join(ROOT, batchPath);

  const irAudit = auditBatchQaIr(batch);
  errors.push(...irAudit.errors.map((e) => `[E2E·IR] ${e}`));
  checks.push(...irAudit.checks);

  const { proc, json: rendJson } = runRender(absBatch, write);
  if (!rendJson) {
    errors.push(
      `[E2E·渲染] 无法解析渲染输出: ${(proc?.stderr || proc?.stdout || '').slice(0, 240)}`,
    );
  } else if (rendJson.ok === false) {
    errors.push(...(rendJson.errors || ['render failed']).map((e) => `[E2E·渲染] ${e}`));
  } else {
    checks.push({ type: 'ir_render', count: (rendJson.rendered || []).length });
    if (write) {
      try {
        const fresh = JSON.parse(fs.readFileSync(absBatch, 'utf8'));
        // merge figure paths back into in-memory batch
        const byId = Object.fromEntries((fresh.items || []).map((it) => [it.id, it]));
        for (const item of batch.items || []) {
          const f = byId[item.id];
          if (!f) continue;
          if (f.source) item.source = f.source;
          if (f.variants) item.variants = f.variants;
        }
      } catch {
        /* ignore */
      }
    }
  }

  const pdfAudit = auditPdfDeliverables(batch, { requirePdf });
  errors.push(...pdfAudit.errors.map((e) => `[E2E·PDF] ${e}`));
  checks.push(...pdfAudit.checks);

  const passed = errors.length === 0;
  const now = new Date().toISOString();

  if (write) {
    for (const item of batch.items || []) {
      for (const obj of [item.source, ...(item.variants || [])]) {
        if (!obj) continue;
        obj.e2e_verify = {
          passed,
          pipeline: PIPELINE,
          schema: QA_IR_SCHEMA,
          checked_at: now,
          ...(passed ? {} : { errors: errors.slice(0, 15) }),
        };
      }
    }
  }

  if (passed) checks.push({ type: 'e2e_oneshot', ok: true });
  return { errors, checks, passed };
}
