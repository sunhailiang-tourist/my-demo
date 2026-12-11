/**
 * 一步到位质检：形式化 QA-IR（题干/图/答案同一真源）
 * 参考 FormalAnalyticGeo / DiagramIR：IR → 渲染 → 确定性校验，禁止纯文本自证。
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';

export const QA_IR_SCHEMA = 'juyifan-qa-ir/v1';

export const VISUAL_KINDS = new Set([
  'none',
  'ascii_only',
  'annulus_n_circles',
  'pinwheel_rect_square',
  'diff_of_squares_puzzle',
  'flowchart_collatz',
  'square_cut_rect',
]);

function isNonEmptyString(v) {
  return typeof v === 'string' && v.trim().length > 0;
}

function norm(s) {
  return String(s || '').replace(/\s+/g, '');
}

/** 校验单题 qa_ir 结构 */
export function validateQaIrStructure(tag, ir) {
  const errors = [];
  if (!ir || typeof ir !== 'object') {
    return [`${tag} 缺少 qa_ir（一步到位绝对门禁：题/图/答须同一形式化真源）`];
  }
  if (ir.schema !== QA_IR_SCHEMA) {
    errors.push(`${tag} qa_ir.schema 须为 ${QA_IR_SCHEMA}`);
  }
  if (!isNonEmptyString(ir.domain)) {
    errors.push(`${tag} qa_ir.domain 不能为空`);
  }
  if (!Array.isArray(ir.givens) || ir.givens.length < 1) {
    errors.push(`${tag} qa_ir.givens 不能为空`);
  }
  if (!Array.isArray(ir.asks) || ir.asks.length < 1) {
    errors.push(`${tag} qa_ir.asks 不能为空`);
  }
  if (!ir.visual || typeof ir.visual !== 'object') {
    errors.push(`${tag} qa_ir.visual 不能为空`);
  } else if (!VISUAL_KINDS.has(ir.visual.kind)) {
    errors.push(`${tag} qa_ir.visual.kind 非法: ${ir.visual.kind}`);
  }
  if (!ir.answer_keys || typeof ir.answer_keys !== 'object' || Object.keys(ir.answer_keys).length < 1) {
    errors.push(`${tag} qa_ir.answer_keys 不能为空（每问对应可核验关键结论）`);
  }
  // asks 与 answer_keys 对齐
  if (Array.isArray(ir.asks) && ir.answer_keys) {
    for (const a of ir.asks) {
      const id = a?.id;
      if (!id || ir.answer_keys[id] == null || String(ir.answer_keys[id]).trim() === '') {
        errors.push(`${tag} qa_ir.asks「${id || '?'}」缺少对应 answer_keys`);
      }
    }
  }
  if (ir.visual?.kind && ir.visual.kind !== 'none') {
    if (ir.visual.kind !== 'ascii_only' && (!ir.visual.params || typeof ir.visual.params !== 'object')) {
      errors.push(`${tag} 配图类 visual.kind=${ir.visual.kind} 须有 visual.params`);
    }
    if (!Array.isArray(ir.visual.must_labels) || ir.visual.must_labels.length < 1) {
      errors.push(`${tag} 配图类须有 visual.must_labels`);
    }
  }
  return errors;
}

/** 题干 ↔ IR 完整性：givens 的关键 token 须出现在题干；optional 严格限额 */
export function checkStemIrConsistency(tag, stem, ir) {
  const errors = [];
  const s = norm(stem);
  const givens = ir.givens || [];
  const optionalCount = givens.filter((g) => g?.optional === true).length;
  if (givens.length >= 2 && optionalCount > Math.floor(givens.length / 2)) {
    errors.push(
      `${tag} qa_ir.givens 中 optional 过多（${optionalCount}/${givens.length}）——禁止大半条件标 optional 逃避题干对齐`,
    );
  }
  for (const g of givens) {
    const tokens = [];
    if (g.id) tokens.push(String(g.id));
    if (g.value != null && g.value !== '') tokens.push(String(g.value));
    if (g.token) tokens.push(String(g.token));
    const hit = tokens.some((t) => t && (s.includes(norm(t)) || String(stem).includes(String(t))));
    if (!hit && g.optional !== true) {
      errors.push(
        `${tag} 题干未体现 qa_ir.given「${g.id || g.token || g.value}」（IR与题干不一致）`,
      );
    }
  }
  return errors;
}

import { textCoversKey } from './verify-solution.mjs';

/** 答案 ↔ IR：answer_keys 结论须同时被答案与思路覆盖（禁「答案对、解析飘」；禁见解析逃答案） */
export function checkAnswerIrConsistency(tag, answer, solution, ir) {
  const errors = [];
  if (/见解析/.test(String(answer || ''))) {
    errors.push(
      `${tag} 答案正文含「见解析」禁止——各问须写可核验结论（证明题写命题/关键式）`,
    );
  }
  for (const [kid, kval] of Object.entries(ir.answer_keys || {})) {
    if (!String(kval || '').trim()) continue;
    const see = /^见解析/.test(String(kval));
    if (see) {
      errors.push(
        `${tag} qa_ir.answer_keys.${kid}=「见解析」禁止（须写可核验结论；证明题写明确命题/式子）`,
      );
      // 仍要求思路可核验
      if (!textCoversKey(solution, kval) && !/证明|说明|故|所以|整除/.test(String(solution || ''))) {
        errors.push(`${tag} 思路未给出可核验证明过程（answer_keys.${kid}）`);
      }
      continue;
    }
    if (!textCoversKey(answer, kval)) {
      errors.push(`${tag} 答案未覆盖 qa_ir.answer_keys.${kid}=「${kval}」（题答不一致）`);
    }
    if (!textCoversKey(solution, kval)) {
      errors.push(`${tag} 思路未覆盖 qa_ir.answer_keys.${kid}=「${kval}」（题思不一致）`);
    }
  }
  return errors;
}

/** 图文：must_labels 须在 ascii / labels / 已渲染图旁白中 */
export function checkVisualLabels(tag, obj, ir) {
  const errors = [];
  const kind = ir.visual?.kind;
  if (!kind || kind === 'none') return errors;

  const ascii = String(obj.figure_ascii || '');
  const labels = [
    ...(ir.visual.must_labels || []),
    ...((obj.figure_spec && obj.figure_spec.labels_in_image) || []),
  ];
  const corpus = ascii + '\n' + labels.join('\n');
  for (const lab of ir.visual.must_labels || []) {
    if (!String(lab).trim()) continue;
    if (!corpus.includes(String(lab))) {
      errors.push(`${tag} 视觉标签「${lab}」未落入 figure_ascii/labels（图文不一致）`);
    }
  }

  if (kind !== 'ascii_only') {
    const refs = [...(obj.figure_paths || []), ...(obj.image_refs || [])];
    if (refs.length === 0 && !ascii.trim()) {
      errors.push(`${tag} visual.kind=${kind} 但无附图资产`);
    }
  }

  // 仅校验「语义参数」（会出现在题干中的量）；忽略内部渲染比例
  const INTERNAL = new Set(['r_ratio', 'small_ratio', 'scale', 'px', 'margin']);
  const params = ir.visual.params || {};
  const stem = String(obj.stem || '');
  const labelBlob = (ir.visual.must_labels || []).join('\n');
  for (const [k, v] of Object.entries(params)) {
    if (INTERNAL.has(k) || k.endsWith('_ratio') || k.endsWith('_px')) continue;
    if (typeof v !== 'number') continue;
    const token = String(v);
    if (
      !stem.includes(token) &&
      !ascii.includes(token) &&
      !labelBlob.includes(token) &&
      !corpus.includes(`${k}=${token}`)
    ) {
      errors.push(`${tag} 图参数 ${k}=${token} 未在题干/标签中出现（规格驱动图文未对齐）`);
    }
  }
  return errors;
}

export function auditBlockQaIr(tag, obj) {
  const ir = obj.qa_ir;
  const errors = [
    ...validateQaIrStructure(tag, ir),
  ];
  if (!ir) return errors;
  errors.push(...checkStemIrConsistency(tag, obj.stem, ir));
  errors.push(...checkAnswerIrConsistency(tag, obj.answer, obj.solution, ir));
  errors.push(...checkVisualLabels(tag, obj, ir));
  return errors;
}

export function auditBatchQaIr(batch) {
  const errors = [];
  const checks = [];
  for (const item of batch.items || []) {
    const tag = item.id || `book_no=${item.book_no}`;
    const blocks = [
      ['原题', item.source],
      ...(item.variants || []).map((v) => [`变式${v.index}`, v]),
    ];
    for (const [label, obj] of blocks) {
      const p = `${tag} ${label}`;
      const errs = auditBlockQaIr(p, obj || {});
      errors.push(...errs);
      checks.push({ item: p, type: 'qa_ir', ok: errs.length === 0 });
    }
  }
  return { errors, checks };
}

/** PDF 成稿门禁。requirePdf=false 仅用于出题阶段内容门禁；finalize 导出后必须 requirePdf=true。 */
export function auditPdfDeliverables(batch, { requirePdf = true } = {}) {
  const errors = [];
  const checks = [];
  const papers = batch.pdf_paths?.papers;
  if (!Array.isArray(papers) || papers.length === 0) {
    if (!requirePdf) {
      checks.push({ type: 'pdf_deferred', ok: true, note: '内容门禁阶段延后 PDF；finalize 导出后硬检' });
      return { errors, checks };
    }
    errors.push(
      '缺少 pdf_paths.papers：一步到位要求 finalize 后成稿可检（已取消 e2e_pdf_pending 逃生）',
    );
    return { errors, checks };
  }

  const needle = Buffer.from('盗版必究', 'utf8');
  for (const paper of papers) {
    for (const key of ['questions', 'answer_solution', 'answers', 'solutions']) {
      const rel = paper.pdf_paths?.[key] || paper[key];
      if (!rel) continue;
      const abs = path.isAbsolute(rel) ? rel : path.join(ROOT, rel);
      if (!fs.existsSync(abs)) {
        errors.push(`成稿 PDF 不存在: ${rel}`);
        continue;
      }
      const st = fs.statSync(abs);
      if (st.size < 3000) {
        errors.push(`成稿 PDF 过小疑似损坏: ${rel} (${st.size}B)`);
      }
      const buf = fs.readFileSync(abs);
      if (buf.includes(needle)) {
        errors.push(`成稿 PDF 检出「盗版必究」水印残留: ${rel}`);
      }
      checks.push({ type: 'pdf', path: rel, size: st.size });
    }
  }
  return { errors, checks };
}
