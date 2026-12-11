/**
 * 精准识别绝对门禁：每道原题/变式必须结构化拆题 + 答案覆盖设问。
 * 由 verify-batch.mjs 调用（勿反向 import verify-batch，避免循环依赖）。
 */
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { ROOT } from './lib.mjs';

function isNonEmptyString(v) {
  return typeof v === 'string' && v.trim().length > 0;
}

function norm(s) {
  return String(s || '').replace(/\s+/g, '');
}

function needsFigure(stem) {
  return /如图|见下图|如下图|看图|按图|图中/.test(String(stem || ''));
}

function collectFigureAssets(obj) {
  const out = [];
  for (const ref of obj.image_refs || []) {
    if (ref) out.push({ kind: 'file', ref: String(ref) });
  }
  for (const ref of obj.figure_paths || []) {
    if (ref) out.push({ kind: 'file', ref: String(ref) });
  }
  if (obj.figure_ascii && String(obj.figure_ascii).trim()) {
    out.push({ kind: 'ascii', ref: 'figure_ascii' });
  }
  return out;
}

/** 答案是否覆盖 asks：必须覆盖全部设问（100%），优先对齐 qa_ir.asks */
function answerCoversAsks(answer, solution, asks, qaAsks = []) {
  const corpus = norm(answer) + '\n' + norm(solution);
  const list = (asks || []).map(String).filter((x) => x.trim());
  if (!list.length) return { ok: false, hit: 0, need: 0 };

  let hit = 0;
  for (let i = 0; i < list.length; i++) {
    const a = list[i];
    const t = norm(a);
    const markers = [
      `(${i + 1})`,
      `（${i + 1}）`,
      `${i + 1}.`,
      qaAsks[i]?.id,
    ]
      .filter(Boolean)
      .map(String);
    const keys =
      t.match(/-?\d+(?:\/\d+)?|[A-Za-z]+|面积|边长|次数|利润|差值|序列|阴影|关系式|整除/g) || [
        t.slice(0, 8),
      ];
    const ok =
      markers.some((m) => corpus.includes(norm(m)) || String(answer).includes(m) || String(solution).includes(m)) ||
      keys.some((k) => k && corpus.includes(norm(k))) ||
      corpus.includes(t.slice(0, Math.min(12, t.length)));
    if (ok) hit++;
  }
  return { ok: hit >= list.length, hit, need: list.length };
}

export function roundPreciseIdentify(batch, batchPath) {
  const errors = [];
  const checks = [];

  for (const item of batch.items || []) {
    const tag = item.id || `book_no=${item.book_no}`;
    const blocks = [
      ['原题', item.source],
      ...(item.variants || []).map((v) => [`变式${v.index}`, v]),
    ];

    for (const [label, obj] of blocks) {
      if (!obj) {
        errors.push(`${tag} ${label} 缺失`);
        continue;
      }
      const p = `${tag} ${label}`;
      const pc = obj.precise_check;

      if (!pc || typeof pc !== 'object') {
        errors.push(`${p} 缺少 precise_check（必须精准识别题干条件/设问后再验算）`);
        continue;
      }

      const givens = pc.givens;
      const asks = pc.asks;
      if (!Array.isArray(givens) || givens.filter((x) => isNonEmptyString(x)).length < 1) {
        errors.push(`${p} precise_check.givens 不能为空（须列出题干已知条件）`);
      }
      if (!Array.isArray(asks) || asks.filter((x) => isNonEmptyString(x)).length < 1) {
        errors.push(`${p} precise_check.asks 不能为空（须列出设问）`);
      }
      if (!isNonEmptyString(pc.recomputed_brief)) {
        errors.push(`${p} precise_check.recomputed_brief 不能为空（独立重算摘要）`);
      }
      if (!isNonEmptyString(pc.checked_at)) {
        errors.push(`${p} precise_check.checked_at 缺失`);
      }

      const cover = answerCoversAsks(obj.answer, obj.solution, asks, obj.qa_ir?.asks || []);
      // 计算覆盖率，禁止手写 true 空头放行
      pc.answer_covers_asks_computed = cover.ok;
      if (!cover.ok) {
        errors.push(
          `${p} 答案/解析未覆盖全部设问（${cover.hit}/${cover.need}）——precise_check.answer_covers_asks 须由覆盖计算为真，禁止空头 true`,
        );
      } else {
        pc.answer_covers_asks = true;
      }

      if (isNonEmptyString(pc.recomputed_brief) && isNonEmptyString(obj.answer)) {
        const a = norm(obj.answer);
        const r = norm(pc.recomputed_brief);
        const numsA = a.match(/-?\d+(?:\.\d+)?/g) || [];
        const numsR = new Set(r.match(/-?\d+(?:\.\d+)?/g) || []);
        const overlap = numsA.filter((n) => numsR.has(n));
        if (
          numsA.length >= 1 &&
          overlap.length === 0 &&
          !a.includes(r.slice(0, 6)) &&
          !r.includes(a.slice(0, 8))
        ) {
          errors.push(`${p} recomputed_brief 与 answer 关键数值无交集（独立重算摘要须对得上答案）`);
        }
      }

      const figured = needsFigure(obj.stem);
      if (figured) {
        if (pc.stem_figure_aligned !== true) {
          errors.push(`${p} 配图题 precise_check.stem_figure_aligned 必须为 true`);
        }
        if (!collectFigureAssets(obj).length) {
          errors.push(`${p} 配图题无附图资产`);
        }
        if (!obj.figure_spec || typeof obj.figure_spec !== 'object') {
          errors.push(`${p} 配图题缺少 figure_spec`);
        }
      }

      checks.push({ item: p, type: 'precise_identify', figured });
    }
  }

  const absBatch = path.isAbsolute(batchPath) ? batchPath : path.join(ROOT, batchPath);
  const proc = spawnSync('python3', ['scripts/verify-figures.py', '--batch', absBatch], {
    cwd: ROOT,
    encoding: 'utf8',
  });
  let figReport = null;
  try {
    figReport = JSON.parse(proc.stdout || '{}');
  } catch {
    errors.push(`附图验算输出无法解析: ${(proc.stderr || proc.stdout || '').slice(0, 300)}`);
  }
  if (proc.status !== 0 || !figReport?.ok) {
    const fe = figReport?.errors || [proc.stderr || 'verify-figures failed'];
    if (Array.isArray(fe)) errors.push(...fe.map((e) => `[附图验算] ${e}`));
    else errors.push(`[附图验算] ${fe}`);
  } else {
    checks.push({ type: 'figure_verify', figured_blocks: figReport.figured_blocks });
  }

  return { errors, checks, figReport };
}
