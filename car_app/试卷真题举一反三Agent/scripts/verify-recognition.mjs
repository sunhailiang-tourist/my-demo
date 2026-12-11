/**
 * R0：原卷识别绝对门禁（PDF/图片 → OCR 双通道 → 与题干交叉证伪）
 * 允许空题干：OCR 先写 stem_draft，--write 时 bootstrap stem，再二次对齐。
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { ROOT } from './lib.mjs';

function runPy(absBatch, write) {
  const args = ['scripts/verify-recognition.py', '--batch', absBatch];
  if (write) args.push('--write');
  const pys = ['/tmp/figvenv/bin/python', 'python3'];
  let last = null;
  for (const py of pys) {
    const proc = spawnSync(py, args, {
      cwd: ROOT,
      encoding: 'utf8',
      maxBuffer: 32 * 1024 * 1024,
    });
    last = proc;
    try {
      const j = JSON.parse(proc.stdout || '{}');
      return { proc, json: j };
    } catch {
      /* try next */
    }
  }
  return { proc: last, json: null };
}

export function round0Recognition(batch, batchPath, { write = false } = {}) {
  const errors = [];
  const checks = [];
  const absBatch = path.isAbsolute(batchPath) ? batchPath : path.join(ROOT, batchPath);

  // 空题干允许进入 OCR（真源优先）；定稿后须有 stem
  for (const item of batch.items || []) {
    const tag = item.id || `book_no=${item.book_no}`;
    const stem = item.source?.stem;
    const hasAssets =
      (item.source?.recognition?.assets || []).length > 0 ||
      (item.source?.image_refs || []).length > 0;
    if (!write && (!stem || !String(stem).trim()) && !hasAssets) {
      errors.push(`${tag} 缺少 source.stem 且无原卷资产（无法 OCR 引导）`);
    }
  }
  if (errors.length) return { errors, checks };

  const r = runPy(absBatch, write);
  if (!r.json) {
    errors.push(
      `[R0·原卷识别] 输出无法解析: ${(r.proc?.stderr || r.proc?.stdout || '').slice(0, 500)}`,
    );
    return { errors, checks };
  }
  if (!r.json.ok) {
    errors.push(...(r.json.errors || ['recognition failed']).map((e) => `[R0·原卷识别] ${e}`));
  } else {
    checks.push({
      type: 'r0_recognition',
      checked_blocks: r.json.checked_blocks,
      schema: r.json.schema,
    });
  }

  if (write) {
    try {
      const fresh = JSON.parse(fs.readFileSync(absBatch, 'utf8'));
      const byId = new Map((fresh.items || []).map((it) => [it.id, it]));
      for (const it of batch.items || []) {
        const f = byId.get(it.id);
        if (f?.source) {
          it.source = it.source || {};
          if (f.source.recognition) it.source.recognition = f.source.recognition;
          if (f.source.stem) it.source.stem = f.source.stem;
          if (f.source.stem_from_ocr != null) it.source.stem_from_ocr = f.source.stem_from_ocr;
        }
      }
    } catch {
      /* ignore */
    }
  }

  // 写回后须有可用题干
  for (const item of batch.items || []) {
    const tag = item.id || `book_no=${item.book_no}`;
    if (!item.source?.stem || String(item.source.stem).trim().length < 12) {
      errors.push(`${tag} 识别后仍无可用 source.stem（OCR stem_draft 未定稿）`);
    }
  }

  return { errors, checks };
}
