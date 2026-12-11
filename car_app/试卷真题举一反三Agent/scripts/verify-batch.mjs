#!/usr/bin/env node
/**
 * 批次举一反三绝对门禁：全量、多轮验证通过后才允许写 JSON / 导出 PDF。
 *
 * Usage:
 *   node scripts/verify-batch.mjs --batch path/to/batch.json [--write]
 *
 * 退出码：0 = 通过；1 = 未通过（禁止产出）
 */
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ROOT } from './lib.mjs';
import { roundPreciseIdentify } from './verify-precise.mjs';
import { roundE2EOneShot } from './verify-e2e.mjs';
import { roundPaperLevel } from './verify-paper-level.mjs';
import { roundSolutionTrace } from './verify-solution.mjs';
import { round3KpAbsolute } from './verify-kp-workflow.mjs';
import { round0Recognition } from './verify-recognition.mjs';
import { keysCoveredByCanonical, checkStudentFacingStem } from './rigor-lib.mjs';

const MIN_ROUNDS_DEFAULT = 3;
const MIN_STEM_LEN = 8;
const MIN_SOLUTION_LEN = 15;
const MC_OPTIONS = ['A', 'B', 'C', 'D', 'E', 'F'];

function parseArgs(argv) {
  const out = { batch: '', write: false, minRounds: MIN_ROUNDS_DEFAULT };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--batch') out.batch = argv[++i];
    else if (argv[i] === '--write') out.write = true;
    else if (argv[i] === '--min-rounds') out.minRounds = Number(argv[++i]);
  }
  return out;
}

function isNonEmptyString(v) {
  return typeof v === 'string' && v.trim().length > 0;
}

function looksLikeMcStem(stem) {
  const opts = stem.match(/(?:^|[\n\r\s（(])([A-F])[\.．、\)）]/gm);
  return opts != null && opts.length >= 3;
}

/** 题干是否依赖附图（几何/数轴图/示意图等） */
export function needsFigure(stem) {
  const s = String(stem || '');
  if (/如图|见下图|如下图|看图|按图|图中/.test(s)) return true;
  // 明显几何图形题且未给出完整坐标/数值条件时，也按需图处理（有「如图」类表述才强制）
  return false;
}

export function collectFigureAssets(obj) {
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

export function resolveFigurePath(ref, batch) {
  const candidates = [];
  if (path.isAbsolute(ref)) candidates.push(ref);
  else {
    candidates.push(path.join(ROOT, ref));
    if (batch?.batch_dir) {
      const bd = path.isAbsolute(batch.batch_dir)
        ? batch.batch_dir
        : path.join(ROOT, batch.batch_dir);
      candidates.push(
        path.join(bd, ref),
        path.join(bd, '错题', ref),
        path.join(bd, '举一反三', ref),
        path.join(bd, '举一反三', 'figures', ref),
      );
    }
  }
  return candidates.find((p) => fs.existsSync(p)) || null;
}

function figExists(fig, batch) {
  return Boolean(resolveFigurePath(fig.ref, batch));
}

function normalizeMcAnswer(answer) {
  const m = String(answer).trim().match(/^([A-FＡ-Ｆ])/);
  if (!m) return null;
  const map = { Ａ: 'A', Ｂ: 'B', Ｃ: 'C', Ｄ: 'D', Ｅ: 'E', Ｆ: 'F' };
  return map[m[1]] || m[1].toUpperCase();
}

/** 第 1 轮：结构完整性 */
function round1Structure(batch, minRounds) {
  const errors = [];
  const checks = [];

  if (!Array.isArray(batch.items) || batch.items.length === 0) {
    errors.push('批次缺少 items 或为空');
    return { errors, checks };
  }

  for (const item of batch.items) {
    const tag = item.id || `book_no=${item.book_no}`;

    if (typeof item.difficulty !== 'number' || item.difficulty < 1 || item.difficulty > 5) {
      errors.push(`${tag} 原题 difficulty 无效（须 1–5）`);
    }

    for (const field of ['stem', 'answer', 'solution']) {
      if (!isNonEmptyString(item.source?.[field])) {
        errors.push(`${tag} source.${field} 缺失或为空`);
      }
    }

    if (!item.verify?.passed || (item.verify?.rounds ?? 0) < minRounds) {
      errors.push(`${tag} 原题 verify 未通过或轮次不足 ${minRounds}`);
    }

    if (!Array.isArray(item.variants) || item.variants.length !== 3) {
      errors.push(`${tag} variants 必须恰好 3 道`);
      continue;
    }

    for (const v of item.variants) {
      const vtag = `${tag} 变式${v.index ?? '?'}`;
      for (const field of ['stem', 'answer', 'solution']) {
        if (!isNonEmptyString(v[field])) {
          errors.push(`${vtag} ${field} 缺失或为空`);
        }
      }
      if (typeof v.difficulty !== 'number' || v.difficulty < 1 || v.difficulty > 5) {
        errors.push(`${vtag} difficulty 无效（须 1–5）`);
      }
      if ((v.verify_rounds ?? 0) < minRounds) {
        errors.push(`${vtag} verify_rounds 不足 ${minRounds}`);
      }
    }

    checks.push({ item: tag, type: 'structure' });
  }

  return { errors, checks };
}

/** 第 2 轮：题目/答案/解析内容合理性 */
function round2Content(batch) {
  const errors = [];
  const checks = [];

  for (const item of batch.items) {
    const tag = item.id || `book_no=${item.book_no}`;

    for (const [label, obj] of [
      ['原题', item.source],
      ...item.variants.map((v) => [`变式${v.index}`, v]),
    ]) {
      const p = `${tag} ${label}`;
      if (obj.stem.trim().length < MIN_STEM_LEN) {
        errors.push(`${p} 题干过短`);
      }
      // 学生卷可读性：禁考点泄漏 / 开场灌水 / □残缺
      errors.push(...checkStudentFacingStem(obj.stem, p));
      if (obj.solution.trim().length < MIN_SOLUTION_LEN) {
        errors.push(`${p} 解析/思路过短，不足以支撑验算`);
      }
      if (looksLikeMcStem(obj.stem)) {
        const ans = normalizeMcAnswer(obj.answer);
        if (!ans || !MC_OPTIONS.includes(ans)) {
          errors.push(`${p} 似选择题但答案不是有效选项（${obj.answer}）`);
        }
      }
      // 需要图的题必须有图，且图文件必须真实存在（几何等题禁止无图出卷）
      if (needsFigure(obj.stem)) {
        const figs = collectFigureAssets(obj);
        if (figs.length === 0) {
          errors.push(
            `${p} 题干需要图（含「如图」或几何图形表述），但缺少 image_refs / figure_paths / figure_ascii；` +
              `必须配图保持题目完整，禁止无图出卷（不得用改写偷懒）`,
          );
        } else {
          for (const fig of figs) {
            if (fig.kind === 'ascii') continue;
            if (!figExists(fig, batch)) {
              errors.push(`${p} 附图不存在或无法解析: ${fig.ref}`);
            }
          }
        }
      }
      checks.push({ item: p, type: 'content' });
    }
  }

  return { errors, checks };
}

/**
 * 第 3 轮：绝对门禁
 * 全量考点拆解 → 按点检索火花 → 真题优先 → 匹配不到才改编/自编
 */
function round3Workflow(batch, { write = false } = {}) {
  return round3KpAbsolute(batch, { write });
}

/** 第 4 轮：难度分布 + 不可降级 */
function round4Difficulty(batch) {
  const errors = [];
  const checks = [];
  let sameCount = 0;
  let upgradeCount = 0;
  const details = [];

  for (const item of batch.items) {
    const tag = item.id || `book_no=${item.book_no}`;
    const src = item.difficulty;
    let itemSame = 0;
    let itemUp = 0;

    for (const v of item.variants) {
      if (v.difficulty < src) {
        errors.push(`${tag} 变式${v.index} 难度 ${v.difficulty} 低于原题 ${src}（禁止降级）`);
      } else if (v.difficulty === src) {
        sameCount++;
        itemSame++;
      } else {
        upgradeCount++;
        itemUp++;
      }
    }

    if (src < 5) {
      if (itemUp === 0) {
        errors.push(`${tag} 须至少 1 道升级变式（考频拔高）`);
      }
      if (itemSame === 0) {
        errors.push(`${tag} 须至少 1 道与原题同难度变式（巩固）`);
      }
    }

    details.push({ item: tag, source: src, same: itemSame, upgraded: itemUp });
  }

  const total = sameCount + upgradeCount;
  const targetSame = Math.floor(total / 2);
  const targetUp = total - targetSame;

  if (sameCount !== targetSame || upgradeCount !== targetUp) {
    errors.push(
      `批次难度分布不符：持平 ${sameCount}/${total}、升级 ${upgradeCount}/${total}，` +
        `要求 50%/50%（目标：持平 ${targetSame}、升级 ${targetUp}）`,
    );
  }

  checks.push({
    type: 'difficulty_distribution',
    same: sameCount,
    upgraded: upgradeCount,
    target_same: targetSame,
    target_upgraded: targetUp,
    per_item: details,
  });

  return { errors, checks, sameCount, upgradeCount, targetSame, targetUp };
}

/** 第 5 轮：程序独立验算（题目/答案/思路一致性） */
function round5MathCorrectness(batch, batchPath, { write = false } = {}) {
  const errors = [];
  const checks = [];

  const absBatch = path.isAbsolute(batchPath) ? batchPath : path.join(ROOT, batchPath);
  const computeSidecar = absBatch.replace(/\.json$/, '.verify-compute.json');
  if (!fs.existsSync(computeSidecar)) {
    errors.push(
      `缺少程序验算规格 ${path.relative(ROOT, computeSidecar)}（每道原题+变式均须有验算规格）`,
    );
    return { errors, checks, math: null };
  }

  const pyArgs = ['scripts/verify-math.py', '--batch', absBatch, '--compute', computeSidecar];
  if (write) pyArgs.push('--write');

  const proc = spawnSync('python3', pyArgs, { cwd: ROOT, encoding: 'utf8' });
  let mathResult = null;
  try {
    mathResult = JSON.parse(proc.stdout || '{}');
  } catch {
    errors.push(`程序验算输出无法解析: ${(proc.stderr || proc.stdout || '').slice(0, 400)}`);
    return { errors, checks, math: null };
  }

  if (proc.status !== 0 || !mathResult.ok) {
    const mathErrors = mathResult.math_verify?.errors || mathResult.error || proc.stderr;
    if (Array.isArray(mathErrors)) {
      errors.push(...mathErrors.map((e) => `[程序验算] ${e}`));
    } else {
      errors.push(`[程序验算] ${mathErrors || '验算失败'}`);
    }
  } else {
    checks.push({ type: 'math_verify', passed: true, blocks: mathResult.math_verify?.checked_blocks });
  }

  if (write && proc.status === 0 && mathResult.ok) {
    const reloaded = JSON.parse(fs.readFileSync(absBatch, 'utf8'));
    for (const item of reloaded.items || []) {
      const tag = item.id || `book_no=${item.book_no}`;
      for (const [label, obj] of [
        ['原题', item.source],
        ...item.variants.map((v) => [`变式${v.index}`, v]),
      ]) {
        const p = `${tag} ${label}`;
        const log = obj.verify_log;
        if (!log?.r1 || !log?.r2 || !log?.r3 || !log?.computed) {
          errors.push(`${p} 缺少 verify_log（须含 r1/r2/r3/computed）`);
          continue;
        }
        if (log.math_passed !== true) {
          errors.push(`${p} verify_log.math_passed 不为 true`);
        }
        const norm = (s) => String(s).replace(/\s+/g, '');
        // 各轮 got 已由引擎与 expect 对齐；此处只校 computed↔answer
        const computed = norm(log.computed);
        const ansN = norm(obj.answer);
        if (computed && ansN && !(ansN.includes(computed) || computed.includes(ansN) || /^[A-F]$/.test(computed))) {
          const cNums = computed.match(/-?\d+(?:\.\d+)?/g) || [];
          const aNums = new Set(ansN.match(/-?\d+(?:\.\d+)?/g) || []);
          if (cNums.length && !cNums.some((n) => aNums.has(n))) {
            errors.push(`${p} computed「${log.computed}」与答案数值无交集`);
          }
        }
        // qa_ir.answer_keys ↔ 验算/答案交叉：禁止 sidecar 自洽但 IR 飘
        const irKeys = obj.qa_ir?.answer_keys;
        if (irKeys && typeof irKeys === 'object') {
          const missing = keysCoveredByCanonical(irKeys, log.computed, obj.answer);
          if (missing.length) {
            errors.push(
              `${p} qa_ir.answer_keys 未被验算/答案覆盖: ${missing.slice(0, 4).join('; ')}`,
            );
          }
        }
      }
    }
    Object.assign(batch, reloaded);
  } else if (proc.status === 0 && mathResult.ok) {
    // 只读门禁：优先 verify_log.computed，否则读 sidecar canonical（禁止无 computed 就跳过交叉）
    let sidecarCanon = {};
    try {
      if (fs.existsSync(computeSidecar)) {
        sidecarCanon = JSON.parse(fs.readFileSync(computeSidecar, 'utf8'));
      }
    } catch {
      sidecarCanon = {};
    }
    for (const item of batch.items || []) {
      const tag = item.id || `book_no=${item.book_no}`;
      for (const [label, obj] of [
        ['原题', item.source],
        ...(item.variants || []).map((v) => [`变式${v.index}`, v]),
      ]) {
        const p = `${tag} ${label}`;
        const irKeys = obj?.qa_ir?.answer_keys;
        if (!irKeys) continue;
        const ck =
          label === '原题'
            ? `${item.id}:source`
            : `${item.id}:variant:${String(label).replace(/变式/, '')}`;
        const computed =
          obj?.verify_log?.computed ??
          sidecarCanon[ck]?.canonical ??
          sidecarCanon[ck]?.checks?.[0]?.expect ??
          '';
        if (!computed && !obj?.verify_log?.computed) {
          errors.push(`${p} 缺少验算结论（verify_log.computed / sidecar.canonical）供 IR 交叉`);
          continue;
        }
        const missing = keysCoveredByCanonical(irKeys, computed, obj.answer);
        if (missing.length) {
          errors.push(
            `${p} qa_ir.answer_keys 未被验算/答案覆盖: ${missing.slice(0, 4).join('; ')}`,
          );
        }
      }
    }
  }

  return { errors, checks, math: mathResult?.math_verify ?? null };
}

/** 汇总多轮验证。requirePdf=false：内容门禁可延后 PDF；finalize 导出后须 true。 */
export function verifyBatch(batch, { minRounds = MIN_ROUNDS_DEFAULT, batchPath = '', write = false, requirePdf = true } = {}) {
  const minR = minRounds || MIN_ROUNDS_DEFAULT;
  const rounds = [];

  const r0 = round0Recognition(batch, batchPath, { write });
  rounds.push({
    round: 0,
    name: '原卷识别·PDF/图片双通道交叉证伪',
    errors: r0.errors,
    checks: r0.checks,
  });

  const r1 = round1Structure(batch, minR);
  rounds.push({ round: 1, name: '结构完整性', errors: r1.errors, checks: r1.checks });

  const r2 = round2Content(batch);
  rounds.push({ round: 2, name: '题目答案解析内容', errors: r2.errors, checks: r2.checks });

  const r3 = round3Workflow(batch, { write });
  rounds.push({
    round: 3,
    name: '考点全量拆解·三形态互异·真题优先',
    errors: r3.errors,
    checks: r3.checks,
  });

  const r4 = round4Difficulty(batch);
  rounds.push({
    round: 4,
    name: '难度分布与不可降级',
    errors: r4.errors,
    checks: r4.checks,
    same: r4.sameCount,
    upgraded: r4.upgradeCount,
  });

  const r5 = round5MathCorrectness(batch, batchPath, { write });
  rounds.push({
    round: 5,
    name: '程序验算·题目答案思路正确性',
    errors: r5.errors,
    checks: r5.checks,
    math: r5.math,
  });

  const r6 = roundPreciseIdentify(batch, batchPath);
  rounds.push({
    round: 6,
    name: '精准识别·图文视觉绝对验算',
    errors: r6.errors,
    checks: r6.checks,
  });

  const r7 = roundE2EOneShot(batch, batchPath, { write, requirePdf });
  rounds.push({
    round: 7,
    name: '一步到位E2E·QA-IR/渲染/成稿',
    errors: r7.errors,
    checks: r7.checks,
  });

  const r89 = roundPaperLevel(batch, batchPath, { requirePdf });
  rounds.push({
    round: 8,
    name: '论文级·附图像素测量反证',
    errors: r89.errors.filter((e) => e.startsWith('[R8')),
    checks: r89.checks.filter((c) => String(c.type || '').startsWith('r8')),
  });
  rounds.push({
    round: 9,
    name: '论文级·PDF逐页光栅审稿',
    errors: r89.errors.filter((e) => e.startsWith('[R9')),
    checks: r89.checks.filter((c) => String(c.type || '').startsWith('r9')),
  });
  // 若有未分类错误一并计入 R8
  const other = r89.errors.filter((e) => !e.startsWith('[R8') && !e.startsWith('[R9'));
  if (other.length) {
    rounds[rounds.length - 2].errors.push(...other);
  }

  const r10 = roundSolutionTrace(batch, batchPath, { write });
  rounds.push({
    round: 10,
    name: '思路结构化证伪·步骤↔答案↔验算',
    errors: r10.errors,
    checks: r10.checks,
  });

  const allErrors = rounds.flatMap((r) => r.errors);
  const passed = allErrors.length === 0;

  const report = {
    rounds: minR,
    internal_rounds: rounds.length,
    passed,
    checked_at: new Date().toISOString(),
    errors: allErrors,
    round_details: rounds.map(({ round, name, errors, same, upgraded }) => ({
      round,
      name,
      error_count: errors.length,
      ...(same != null ? { same, upgraded } : {}),
    })),
    difficulty_summary: passed
      ? {
          same: r4.sameCount,
          upgraded: r4.upgradeCount,
          target_same: r4.targetSame,
          target_upgraded: r4.targetUp,
        }
      : null,
    notes: passed
      ? `已通过 ${rounds.length} 轮绝对门禁（含 R0 原卷识别 + R8/R9 图页 + R10 思路证伪），允许产出`
      : `未通过门禁：${allErrors.length} 项问题，禁止产出 JSON/PDF`,
  };

  return { passed, report };
}

export function assertBatchVerified(batch, opts = {}) {
  const { passed, report } = verifyBatch(batch, opts);
  if (!passed) {
    const msg =
      `批次验证门禁未通过，禁止写 JSON / 导出 PDF。\n` +
      report.errors.map((e, i) => `  ${i + 1}. ${e}`).join('\n');
    const err = new Error(msg);
    err.report = report;
    throw err;
  }
  return report;
}

function loadBatch(batchPath) {
  const abs = path.isAbsolute(batchPath) ? batchPath : path.join(ROOT, batchPath);
  if (!fs.existsSync(abs)) throw new Error(`批次 JSON 不存在: ${abs}`);
  return { abs, batch: JSON.parse(fs.readFileSync(abs, 'utf8')) };
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.batch) throw new Error('需要 --batch');

  const { abs, batch } = loadBatch(args.batch);
  const { passed, report } = verifyBatch(batch, {
    minRounds: args.minRounds,
    batchPath: abs,
    write: args.write,
  });

  batch.verify = report;

  if (args.write && passed) {
    fs.writeFileSync(abs, JSON.stringify(batch, null, 2), 'utf8');
  }

  console.log(JSON.stringify({ ok: passed, batch: path.relative(ROOT, abs), verify: report }, null, 2));

  if (!passed) process.exit(1);
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1]);
if (isMain) {
  main();
}
