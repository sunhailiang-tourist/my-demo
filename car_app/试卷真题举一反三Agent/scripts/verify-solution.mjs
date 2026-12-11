/**
 * R10：思路结构化证伪
 * - 强制 solution_trace（关键步骤 ↔ answer_keys ↔ 解析正文）
 * - 每个 answer_key 的结论必须同时出现在答案与思路中
 * - 验算中间量须落入思路
 * - 多问号题思路须分点；须有推导信号（非仅复读答案）
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';

export const SOLUTION_TRACE_SCHEMA = 'juyifan-solution-trace/v1';

function isNonEmptyString(v) {
  return typeof v === 'string' && v.trim().length > 0;
}

export function norm(s) {
  return String(s || '')
    .replace(/²/g, '^2')
    .replace(/³/g, '^3')
    .replace(/₄/g, '4')
    .replace(/₈/g, '8')
    .replace(/×/g, '*')
    .replace(/÷/g, '/')
    .replace(/（/g, '(')
    .replace(/）/g, ')')
    .replace(/，/g, ',')
    .replace(/；/g, ';')
    .replace(/\s+/g, '');
}

/** 从 answer_key 抽出可核验「结论」片段 */
export function keyConclusionParts(kval) {
  const raw = String(kval || '').trim();
  if (!raw) return { kind: 'empty', parts: [] };
  if (/^见解析/.test(raw)) return { kind: 'see_solution', parts: [] };

  const parts = [];
  const chunks = raw.split(/[;；|/]/).map((x) => x.trim()).filter(Boolean);
  for (const c of chunks) {
    parts.push(c);
    const beforeParen = c.split(/[（(]/)[0].trim();
    if (beforeParen && beforeParen !== c) parts.push(beforeParen);
    const eq = c.split('=');
    if (eq.length > 1) {
      const rhs = eq[eq.length - 1].trim().replace(/[）)]+$/g, '');
      if (rhs) parts.push(rhs);
    }
    // 「A与B」两种表示
    if (/与/.test(c)) {
      for (const side of c.split(/与/)) {
        const t = side.trim();
        if (t) parts.push(t);
      }
    }
  }
  // 去重保序
  const seen = new Set();
  const uniq = [];
  for (const p of parts) {
    const n = norm(p);
    if (!n || seen.has(n)) continue;
    seen.add(n);
    uniq.push(p);
  }
  return { kind: 'value', parts: uniq };
}

/** 文本是否覆盖某 answer_key（允许等价写法） */
export function textCoversKey(text, kval) {
  const rawText = String(text || '');
  const nText = norm(rawText);
  const { kind, parts } = keyConclusionParts(kval);
  if (kind === 'empty') return false;
  if (kind === 'see_solution') {
    return /故|所以|因此|得|即|则|=|⇒|→|被|整除|等于/.test(rawText) && nText.length >= 10;
  }

  // 圈号答案 ①③
  if (/[①②③④⑤⑥⑦⑧⑨⑩]/.test(String(kval))) {
    const circ = String(kval).match(/[①②③④⑤⑥⑦⑧⑨⑩]/g) || [];
    if (circ.length && circ.every((c) => rawText.includes(c))) return true;
  }

  // 「A或B或C」——每个选项片段命中即可
  if (/或/.test(String(kval))) {
    const alts = String(kval)
      .split(/或/)
      .map((x) => x.replace(/^n=/, '').trim())
      .filter(Boolean);
    if (alts.length >= 2 && alts.every((a) => nText.includes(norm(a)) || rawText.includes(a))) {
      return true;
    }
  }

  // 逗号序列：6,3,10 → 允许 6→3→10 或空格分隔
  if (/,|，/.test(String(kval)) && !/或/.test(String(kval))) {
    const seq = String(kval)
      .split(/[,，]/)
      .map((x) => norm(x))
      .filter(Boolean);
    if (seq.length >= 3 && seq.every((s) => nText.includes(s))) return true;
  }

  for (const p of parts) {
    const np = norm(p);
    if (!np) continue;
    if (nText.includes(np)) return true;
    // (a-b)(a+b) → 两边因子分别出现
    const m = np.match(/^\((.+)\)\((.+)\)$/);
    if (m && nText.includes(m[1]) && nText.includes(m[2])) return true;
    // 利润5(m-n) / 5(m-n)
    if (np.includes('利润') && nText.includes(np.replace('利润', ''))) return true;
    // ±√3 / sqrt(3)
    if (np.includes('√') && nText.includes(np.replace(/√/g, 'sqrt'))) return true;
    if (np.includes('√') && /√|sqrt|根号/.test(rawText) && nText.includes(norm(np.replace(/±/g, '')))) {
      return true;
    }
    // 能被9整除 ↔ 整除 / 9的倍数
    if (/整除/.test(String(kval)) && /整除|倍数|能被/.test(rawText)) {
      const num = String(kval).match(/\d+/);
      if (!num || rawText.includes(num[0])) return true;
    }
    // 乙更省10元 ↔ 省10 / 少10 / 便宜10
    if (/省\d+/.test(String(kval))) {
      const mm = String(kval).match(/省(\d+)/);
      if (mm && (new RegExp(`省\\s*${mm[1]}|少\\s*${mm[1]}|便宜\\s*${mm[1]}|少花\\s*${mm[1]}`)).test(rawText)) {
        return true;
      }
    }
  }
  return false;
}

function hasDerivationSignal(solution, answer) {
  const sol = String(solution || '');
  if (/[=＝≈⇒→]|故|所以|因此|得|即|则|代入|化简|展开|因式|面积|剩余|差|商|积/.test(sol)) {
    return true;
  }
  // 选择题：须点明选项
  if (/^[A-Da-d]/.test(String(answer || '').trim())) {
    return /选|故选|答案/.test(sol);
  }
  // 解析显著长于答案，视为有展开
  return norm(sol).length >= Math.max(12, Math.floor(norm(answer).length * 1.15));
}

function multipartMarkers(text) {
  const t = String(text || '');
  const marks = new Set();
  // 仅认标准分点 (1)(2)(3) / （一）（二），避免把答案里的数字误判为问号
  for (const m of t.matchAll(/[（(]\s*([1-6]|[一二三四五六])\s*[）)]/g)) {
    marks.add(m[1]);
  }
  return marks;
}

function loadComputeExpects(batchPath) {
  if (!batchPath) return {};
  const abs = path.isAbsolute(batchPath) ? batchPath : path.join(ROOT, batchPath);
  const side = abs.replace(/\.json$/i, '.verify-compute.json');
  if (!fs.existsSync(side)) return {};
  try {
    return JSON.parse(fs.readFileSync(side, 'utf8'));
  } catch {
    return {};
  }
}

function computeKey(itemId, label) {
  if (label === '原题') return `${itemId}:source`;
  const m = String(label).match(/变式\s*(\d+)/);
  if (m) return `${itemId}:variant:${m[1]}`;
  return '';
}

function nSolIncludes(obj, b) {
  return norm(obj?.solution || '').includes(norm(b));
}

/** 从现有 solution / answer_keys 生成 trace（仅人工排障工具；带 generated 标记，门禁一律拒绝） */
export function buildSolutionTrace(obj) {
  const keys = obj?.qa_ir?.answer_keys || {};
  const sol = String(obj?.solution || '');
  const lines = sol
    .split(/\n+/)
    .map((l) => l.trim())
    .filter((l) => l.length >= 2);

  const steps = [];
  let i = 1;
  const askIds = Object.keys(keys);
  if (askIds.length === 0) {
    for (const line of lines.slice(0, 3)) {
      steps.push({
        id: `s${i++}`,
        claim: line.slice(0, 160),
        binds: extractBindsFromText(line),
        ask: 'q1',
      });
    }
  } else {
    for (const askId of askIds) {
      const kval = keys[askId];
      const line =
        lines.find((l) => textCoversKey(l, kval)) ||
        lines.find((l) => l.includes(`(${askId.replace(/^q/, '')})`) || l.includes(`（${askId.replace(/^q/, '')}）`)) ||
        `结论：${kval}`;
      const binds = [
        ...keyConclusionParts(kval).parts.slice(0, 3).map(String),
        ...extractBindsFromText(line),
      ];
      const uniq = [...new Set(binds.map((b) => String(b).trim()).filter(Boolean))];
      const safe = uniq.filter((b) => textCoversKey(sol, b) || norm(sol).includes(norm(b)));
      steps.push({
        id: `s${i++}`,
        claim: line.slice(0, 160),
        binds: (safe.length ? safe : extractBindsFromText(line)).slice(0, 6),
        ask: askId,
      });
    }
  }

  return { schema: SOLUTION_TRACE_SCHEMA, generated: true, steps };
}

function extractBindsFromText(line) {
  const out = [];
  const n = String(line);
  for (const m of n.matchAll(/-?\d+(?:\.\d+)?(?:\/\d+)?/g)) {
    if (m[0].length >= 2 || /[./]/.test(m[0])) out.push(m[0]);
  }
  for (const m of n.matchAll(/[A-Za-z][A-Za-z0-9¹²³₀-₉]*²?(?:\^[0-9]+)?/g)) {
    if (m[0].length <= 12) out.push(m[0]);
  }
  for (const m of n.matchAll(/[a-zA-Z0-9()+\-*/^²]+(?:[=＝][a-zA-Z0-9()+\-*/^²]+)+/g)) {
    out.push(m[0]);
  }
  return [...new Set(out)].slice(0, 8);
}

function isTrivialBind(b) {
  const s = String(b || '').trim();
  if (!s) return true;
  // 单位数字过弱，禁止单独作唯一 bind
  if (/^\d$/.test(s)) return true;
  return false;
}

function validateSolutionTrace(tag, obj) {
  const errors = [];
  let trace = obj.solution_trace;
  if (!trace || typeof trace !== 'object') {
    errors.push(`${tag} 缺少 solution_trace（思路结构化证伪绝对门禁）`);
    return errors;
  }
  if (trace.generated === true || trace.auto === true) {
    errors.push(`${tag} solution_trace 禁止自动生成件（generated=true）——须人工写出可核验步骤`);
  }
  if (trace.schema !== SOLUTION_TRACE_SCHEMA) {
    errors.push(`${tag} solution_trace.schema 须为 ${SOLUTION_TRACE_SCHEMA}`);
  }
  if (!Array.isArray(trace.steps) || trace.steps.length < 1) {
    errors.push(`${tag} solution_trace.steps 不能为空`);
    return errors;
  }

  const sol = String(obj.solution || '');
  const nSol = norm(sol);
  const keys = obj.qa_ir?.answer_keys || {};
  const askIds = Object.keys(keys);

  if (askIds.length && trace.steps.length < askIds.length) {
    errors.push(
      `${tag} solution_trace.steps 数量 ${trace.steps.length} < answer_keys ${askIds.length}（每问至少一步）`,
    );
  }

  const coveredAsks = new Set();
  for (const [idx, step] of trace.steps.entries()) {
    const sid = step?.id || `steps[${idx}]`;
    if (!isNonEmptyString(step?.claim)) {
      errors.push(`${tag} solution_trace.${sid}.claim 不能为空`);
      continue;
    }
    const claim = String(step.claim);
    const claimInSol =
      nSol.includes(norm(claim)) ||
      (norm(claim).length >= 8 &&
        [...claim.matchAll(/[\u4e00-\u9fff]{2,}|[A-Za-z0-9^=+\-*/()]+/g)].filter((m) =>
          nSol.includes(norm(m[0])),
        ).length >= 2);
    let binds = Array.isArray(step.binds) ? step.binds.map(String).filter(Boolean) : [];
    const strongBinds = binds.filter((b) => !isTrivialBind(b));
    if (!binds.length) {
      errors.push(`${tag} solution_trace.${sid}.binds 不能为空（须钉死可核验中间量/结论）`);
    } else if (!strongBinds.length) {
      errors.push(
        `${tag} solution_trace.${sid}.binds 不能全是弱绑定（单位数字等）——须含≥2位数量或代数式`,
      );
    }
    let bindHits = 0;
    for (const b of binds) {
      if (nSol.includes(norm(b)) || textCoversKey(sol, b)) bindHits++;
      else errors.push(`${tag} 思路未出现 solution_trace.${sid}.bind「${b}」`);
    }
    if (!claimInSol && bindHits === 0) {
      errors.push(`${tag} solution_trace.${sid}.claim 未在思路正文中体现`);
    }
    if (step.ask) coveredAsks.add(String(step.ask));
    // 步骤自身（claim+binds）须覆盖该 ask 的 key——禁止只靠整篇 solution 漂过
    if (step.ask && keys[step.ask] != null && !/^见解析/.test(String(keys[step.ask]))) {
      const stepBlob = claim + ';' + binds.join(';');
      if (!textCoversKey(stepBlob, keys[step.ask])) {
        errors.push(
          `${tag} solution_trace.${sid} 步骤正文未覆盖 answer_keys.${step.ask}=「${keys[step.ask]}」（禁止整篇解析代偿）`,
        );
      }
    }
  }

  for (const askId of askIds) {
    if (!coveredAsks.has(askId)) {
      const ok = trace.steps.some((s) =>
        textCoversKey(String(s.claim || '') + (s.binds || []).join(';'), keys[askId]),
      );
      if (!ok) {
        errors.push(`${tag} solution_trace 未覆盖设问 ${askId}`);
      }
    }
  }

  return errors;
}

function auditBlockSolution(tag, obj, computeBlock) {
  const errors = [];
  if (!obj) {
    errors.push(`${tag} 缺失`);
    return errors;
  }
  if (!isNonEmptyString(obj.solution)) {
    errors.push(`${tag} 缺少 solution 思路`);
    return errors;
  }
  if (!isNonEmptyString(obj.answer)) {
    errors.push(`${tag} 缺少 answer`);
    return errors;
  }

  const ir = obj.qa_ir;
  const keys = ir?.answer_keys || {};

  // 1) 每个 answer_key：答案与思路双覆盖
  for (const [kid, kval] of Object.entries(keys)) {
    if (!textCoversKey(obj.answer, kval) && !/^见解析/.test(String(kval))) {
      // 答案允许用更短结论；若答案完全不沾边则失败
      const parts = keyConclusionParts(kval).parts;
      const ansHit = parts.some((p) => norm(obj.answer).includes(norm(p)));
      if (!ansHit && !textCoversKey(obj.answer, kval)) {
        errors.push(`${tag} 答案未覆盖 qa_ir.answer_keys.${kid}=「${kval}」`);
      }
    }
    if (!textCoversKey(obj.solution, kval)) {
      errors.push(`${tag} 思路未覆盖 qa_ir.answer_keys.${kid}=「${kval}」（禁止答案对、解析飘）`);
    }
  }

  // 2) 推导信号
  if (!hasDerivationSignal(obj.solution, obj.answer)) {
    errors.push(`${tag} 思路缺少推导过程（仅复读答案或过短）`);
  }

  // 3) 多问号分点：以题干分点为准（答案分点作补充，但忽略答案里夹带的非问号数字）
  const stemMarks = multipartMarkers(obj.stem);
  if (stemMarks.size >= 2) {
    const solMarks = multipartMarkers(obj.solution);
    for (const m of stemMarks) {
      if (!solMarks.has(m)) {
        errors.push(`${tag} 多问号题思路缺少分点「(${m})」`);
      }
    }
  }

  // 4) solution_trace 结构
  errors.push(...validateSolutionTrace(tag, obj));

  // 5) 仅当验算 expect 本身是最终答案的一部分时，才要求出现在思路中
  //    （禁止把验算用的辅助代入值硬塞进思路门禁）
  if (computeBlock?.canonical && computeBlock?.checks && Array.isArray(computeBlock.checks)) {
    const canon = norm(computeBlock.canonical);
    const nSol = norm(obj.solution) + norm(obj.answer);
    for (const chk of computeBlock.checks) {
      if (chk.expect == null) continue;
      const ex = String(chk.expect).trim();
      if (!ex || ex === 'true' || ex === 'True') continue;
      if (ex.length > 24) continue;
      if (!canon.includes(norm(ex))) continue;
      if (!nSol.includes(norm(ex)) && !textCoversKey(obj.solution, ex)) {
        errors.push(
          `${tag} 思路/答案未出现答案关键验算量 expect=「${ex}」（R5↔思路未对齐）`,
        );
      }
    }
  }

  // 6) precise_check.recomputed_brief 须覆盖 keys
  const brief = obj.precise_check?.recomputed_brief;
  if (isNonEmptyString(brief)) {
    for (const [kid, kval] of Object.entries(keys)) {
      if (/^见解析/.test(String(kval))) continue;
      if (!textCoversKey(brief, kval) && !textCoversKey(brief + obj.answer, kval)) {
        errors.push(`${tag} precise_check.recomputed_brief 未覆盖 answer_keys.${kid}`);
      }
    }
  }

  return errors;
}

export function roundSolutionTrace(batch, batchPath, { write = false } = {}) {
  const errors = [];
  const checks = [];
  const compute = loadComputeExpects(batchPath);

  for (const item of batch.items || []) {
    const tag = item.id || `book_no=${item.book_no}`;
    const blocks = [
      ['原题', item.source],
      ...(item.variants || []).map((v) => [`变式${v.index}`, v]),
    ];
    for (const [label, obj] of blocks) {
      const p = `${tag} ${label}`;
      // 禁止 write 时自动拼装假 solution_trace：须人工/上游显式写出可核验步骤
      const ck = computeKey(item.id, label);
      const errs = auditBlockSolution(p, obj, compute[ck]);
      errors.push(...errs);
      checks.push({ item: p, type: 'solution_trace', ok: errs.length === 0 });
    }
  }

  return { errors, checks };
}
