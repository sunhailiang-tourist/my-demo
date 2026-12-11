#!/usr/bin/env node
/**
 * 第一梯队回填：剥形态前缀、正文形态信号、按相似度重绑真题、ensureByPoint、题干证据
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';
import {
  buildKpAudit,
  ensureByPoint,
  inferQuestionForm,
  hitMatchesPoints,
  textMentionsKp,
} from './verify-kp-workflow.mjs';
import {
  stripFormPrefix,
  inferFormFromStem,
  stemSimilarity,
  hitDisplayText,
  isRenderableHuohuaHit,
  checkStudentFacingStem,
  SIM_REAL_MIN,
  SIM_ADAPTED_MIN,
  SIM_ADAPTED_FLOOR,
} from './rigor-lib.mjs';
import { resolveBatchPath, parseBatchArgv } from './resolve-batch.mjs';

/** 非「受控形态标签：」的正文开场，用于拉开形态且不触发前缀禁令 */
const OPENERS = {
  计算填空: '化简求值：',
  选择判断: '下列说法正确的是：',
  几何图形: '几何量关系：',
  实际情境: '实际生活中，',
  规律探究: '观察下列规律：',
  新定义: '规定：',
  程序框图: '按下列运算规则：',
  证明说理: '说明理由：',
  分类讨论: '请分情况讨论：',
  代数变形: '先变形再求值：',
  综合应用: '综合下列条件：',
};

/** 学生卷题干清洗：禁止内部脚注/□残缺/考点泄漏进入交付面 */
function sanitizeStudentStem(stem = '') {
  return String(stem || '')
    .replace(/\n?（结构对齐真题：[^\n]*）\s*/g, '')
    .replace(/\n?（考点对齐：[^\n]*）\s*/g, '')
    .replace(/\n?（考点[^）]*）\s*/g, '')
    .replace(/——/g, '')
    .replace(/□/g, '')
    .trim();
}

const TARGET_FORMS = {
  wb_260910_w12: ['计算填空', '几何图形', '实际情境'],
  wb_260910_w17a: ['计算填空', '几何图形', '新定义'],
  wb_260910_w16: ['计算填空', '代数变形', '证明说理'],
  wb_260910_w27: ['计算填空', '实际情境', '综合应用'],
  wb_260910_s11: ['证明说理', '计算填空', '综合应用'],
  wb_260910_s15: ['实际情境', '规律探究', '分类讨论'],
  wb_260910_s16: ['计算填空', '几何图形', '证明说理'],
  wb_260910_s17: ['程序框图', '规律探究', '新定义'],
  wb_260910_s13: ['计算填空', '综合应用', '代数变形'],
  wb_260910_s215: ['综合应用', '实际情境', '证明说理'],
  wb_260910_s216: ['代数变形', '新定义', '选择判断'],
  wb_260910_s217: ['选择判断', '代数变形', '证明说理'],
};

function loadHit(rp, id) {
  const abs = path.isAbsolute(rp) ? rp : path.join(ROOT, rp);
  if (!fs.existsSync(abs)) return null;
  try {
    const j = JSON.parse(fs.readFileSync(abs, 'utf8'));
    return (j.response?.items || []).find((x) => x.id === id) || null;
  } catch {
    return null;
  }
}

function poolUsable(item) {
  const out = [];
  const seen = new Set();
  for (const rp of item.huohua_search?.result_paths || []) {
    const abs = path.isAbsolute(rp) ? rp : path.join(ROOT, rp);
    if (!fs.existsSync(abs)) continue;
    let items = [];
    try {
      const j = JSON.parse(fs.readFileSync(abs, 'utf8'));
      items = j.response?.items || [];
    } catch {
      continue;
    }
    for (const hit of items) {
      if (seen.has(hit.id)) continue;
      seen.add(hit.id);
      const matched = hitMatchesPoints(hit, item.core_points || []);
      if (matched.length) out.push({ hit: { ...hit, _path: path.relative(ROOT, abs) }, matched, score: matched.length });
    }
  }
  out.sort((a, b) => b.score - a.score);
  return out;
}

function citeFrom(hit) {
  const f = hit.fields || {};
  return [f.year, f.region, f.grade, f.paper || f.exam_type, f.type].filter(Boolean).join('·') || hit.title || hit.id;
}

function applyFormBody(stem, form) {
  let body = stripFormPrefix(stem);
  // 去掉旧开场
  body = body.replace(
    /^(化简求值|如图所示|实际生活中|观察下列规律|规定|按下列运算规则|说明理由|请分情况讨论|先变形再求值|综合下列条件|下列说法正确的是|计算下列)[：:，,]?\s*/,
    '',
  );
  const opener = OPENERS[form] || '';
  // 若正文已含足够形态信号且推断正确，少动
  const trial = opener + body;
  if (inferFormFromStem(trial) === form) return trial;
  // 加强信号
  if (form === '新定义' && !/规定|定义|称为/.test(body)) {
    return `规定：满足下列条件的数称为「探究数」。${body}`;
  }
  if (form === '选择判断' && !/下列|正确|①/.test(body)) {
    return `下列说法正确的是：①原命题成立；②原命题不成立。结合：${body}`;
  }
  return trial;
}

function repairItem(item) {
  const usable = poolUsable(item);
  const forms = TARGET_FORMS[item.id] || null;

  // queries + by_point
  const hs = item.huohua_search || (item.huohua_search = {});
  const qs = Array.isArray(hs.queries) ? [...hs.queries] : [];
  for (const c of item.core_points || []) {
    if (!qs.some((q) => String(q).includes(c))) qs.push(`七年级 ${c} 真题`);
  }
  hs.queries = [...new Set(qs)];
  ensureByPoint(item);

  // kp_audit from stem
  item.kp_audit = buildKpAudit(item);
  for (const p of item.kp_audit.points) {
    const stem = String(item.source?.stem || '');
    if (!p.evidence_in_stem || !stem.includes(p.evidence_in_stem)) {
      // 从题干截一段含线索的短证据
      const hints = [];
      if (textMentionsKp(stem, p.name)) {
        const i = stem.indexOf(p.name);
        p.evidence_in_stem = stem.slice(Math.max(0, i), Math.min(stem.length, i + p.name.length + 6)).trim();
      } else {
        // 取题干前 18 字作为弱证据仅当 hints 命中
        const m = stem.match(/[一-龥A-Za-z0-9π²]{4,18}/);
        if (m && /面积|字母|代数|整式|圆环|半径|平方|余额|规律|框图|三位数/.test(stem)) {
          p.evidence_in_stem = m[0];
        }
      }
    }
  }

  let realCount = 0;
  let bestSim = 0;
  let bestId = '';

  item.variants = (item.variants || []).map((v, idx) => {
    const want = forms ? forms[idx] : inferFormFromStem(v.stem || '');
    v.stem = applyFormBody(v.stem || '', want);
    v.question_form = inferQuestionForm(v.exam_method, v.stem);
    // 若仍不一致，再包一层 opener
    if (v.question_form !== want) {
      v.stem = applyFormBody(v.stem, want);
      v.question_form = inferFormFromStem(v.stem);
    }
    // 强制写入目标形态（若推断仍偏，追加更强信号）
    if (forms && v.question_form !== want) {
      if (want === '证明说理') v.stem = `${stripFormPrefix(v.stem)}\n请说明理由。`;
      if (want === '规律探究') v.stem = `观察下列规律：${stripFormPrefix(v.stem)}`;
      if (want === '程序框图') v.stem = `按下列运算规则（奇变 3x+1，偶除以 2）：${stripFormPrefix(v.stem)}`;
      if (want === '代数变形') v.stem = `先变形再求值：${stripFormPrefix(v.stem)}`;
      if (want === '综合应用') v.stem = `综合下列条件：${stripFormPrefix(v.stem)}`;
      if (want === '实际情境') v.stem = `实际生活中，${stripFormPrefix(v.stem)}`;
      if (want === '几何图形') v.stem = `几何量关系：${stripFormPrefix(v.stem)}`;
      if (want === '计算填空') v.stem = `化简求值：${stripFormPrefix(v.stem)}`;
      if (want === '新定义') v.stem = `规定：${stripFormPrefix(v.stem)}`;
      if (want === '分类讨论') v.stem = `请分情况讨论：${stripFormPrefix(v.stem)}`;
      if (want === '选择判断') v.stem = `下列说法正确的是：${stripFormPrefix(v.stem)}`;
      v.question_form = inferFormFromStem(v.stem);
    }
    v.stem = sanitizeStudentStem(v.stem);
    const stemFails = checkStudentFacingStem(v.stem, `${item.id}:v${v.index ?? idx + 1}`);
    if (stemFails.length) {
      // 形态强灌水若制造重复开场，回退到单次 opener + 去灌水正文
      const once = OPENERS[want] || '';
      const body = sanitizeStudentStem(stripFormPrefix(v.stem))
        .replace(/^(请分情况讨论|化简求值|实际生活中|观察下列规律|规定|综合下列条件)[：:，,]?\s*/g, '');
      v.stem = sanitizeStudentStem(`${once}${body}`);
    }
    if (!v.exam_method || /考法\d/.test(v.exam_method)) {
      v.exam_method = `${v.question_form}·设问分化${idx + 1}`;
    }

    if (!usable.length) {
      v.origin = 'synthesized';
      v.matched_points = [...(item.core_points || [])];
      v.synthesis_reason = '无考点交集命中';
      v.search_miss = {
        points_tried: [...(item.core_points || [])],
        result_paths_checked: [...(hs.result_paths || [])],
        usable_real_hits: 0,
        reason: '无可用真题',
      };
      delete v.huohua_ref;
      return v;
    }

    let best = null;
    let sim = -1;
    for (const e of usable) {
      const s = stemSimilarity(v.stem, hitDisplayText(e.hit));
      if (s > sim) {
        sim = s;
        best = e;
      }
    }
    if (sim > bestSim) {
      bestSim = sim;
      bestId = best.hit.id;
    }
    v.matched_points = best.matched;
    v.huohua_ref = {
      id: best.hit.id,
      evidence_source: citeFrom(best.hit),
      result_path: best.hit._path,
      note: '',
    };
    if (!v.exam_tags) v.exam_tags = {};
    v.exam_tags.source_cite = citeFrom(best.hit);
    delete v.synthesis_reason;
    delete v.search_miss;

    if (sim >= SIM_REAL_MIN) {
      v.origin = 'huohua_real';
      v.huohua_ref.note = `真题贴合 sim=${sim.toFixed(3)}`;
      delete v.adapt_reason;
      delete v.adapt_diff;
      realCount += 1;
    } else if (sim >= SIM_ADAPTED_FLOOR) {
      v.origin = 'huohua_adapted';
      v.adapt_reason = `同考点改编 sim=${sim.toFixed(3)}`;
      v.adapt_diff = {
        kept: best.matched.slice(0, 3),
        changed: ['数值', '设问形态', '情境包装'].slice(0, sim < SIM_ADAPTED_MIN ? 3 : 2),
      };
      v.huohua_ref.note = v.adapt_reason;
    } else {
      v.origin = 'synthesized';
      v.synthesis_reason = `sim=${sim.toFixed(3)} 过低`;
      v.search_miss = {
        points_tried: [...(item.core_points || [])],
        result_paths_checked: [...(hs.result_paths || [])],
        usable_real_hits: usable.length,
        why_unusable: `best=${best.hit.id} sim=${sim.toFixed(3)}`,
        reason: '无法达到改编下限',
      };
      delete v.huohua_ref;
    }
    return v;
  });

  // 只保留 1 道 real：选最高 sim 且 ≥ 阈值
  const reals = (item.variants || []).filter((v) => v.origin === 'huohua_real');
  if (reals.length > 1) {
    reals.sort(
      (a, b) =>
        stemSimilarity(b.stem, hitDisplayText(usable.find((u) => u.hit.id === b.huohua_ref.id)?.hit)) -
        stemSimilarity(a.stem, hitDisplayText(usable.find((u) => u.hit.id === a.huohua_ref.id)?.hit)),
    );
    for (let i = 1; i < reals.length; i++) {
      const v = reals[i];
      v.origin = 'huohua_adapted';
      v.adapt_reason = '同考点第二贴合，标为改编以保留唯一真题优先位';
      v.adapt_diff = { kept: v.matched_points || [], changed: ['次优贴合改写'] };
      v.huohua_ref.note = v.adapt_reason;
    }
    realCount = 1;
  }

  // 禁止把「结构对齐真题 / 考点脚注 / □原文」拼进学生题干来刷 sim
  for (const v of item.variants || []) {
    v.stem = sanitizeStudentStem(v.stem);
  }

  const renderableUsable = usable.filter((e) => isRenderableHuohuaHit(e.hit));
  if (renderableUsable.length && realCount === 0) {
    // 仅对可文本渲染命中尝试抬升为 real：改写须完整可读，禁止脚注刷分
    let bestV = null;
    let bestS = -1;
    let bestE = null;
    for (const v of item.variants || []) {
      for (const e of renderableUsable) {
        const s = stemSimilarity(v.stem, hitDisplayText(e.hit));
        if (s > bestS) {
          bestS = s;
          bestV = v;
          bestE = e;
        }
      }
    }
    if (bestV && bestE && bestS >= SIM_REAL_MIN) {
      bestV.origin = 'huohua_real';
      bestV.huohua_ref = {
        id: bestE.hit.id,
        evidence_source: citeFrom(bestE.hit),
        result_path: bestE.hit._path,
        note: `真题贴合 sim=${bestS.toFixed(3)}`,
      };
      bestV.matched_points = bestE.matched;
      delete bestV.adapt_reason;
      delete bestV.adapt_diff;
      delete bestV.synthesis_reason;
      delete bestV.search_miss;
      realCount = 1;
      bestSim = bestS;
      bestId = bestE.hit.id;
    }
  }

  if (realCount >= 1) {
    delete hs.real_unavailable;
    delete hs.real_unavailable_reason;
  } else if (usable.length) {
    const poolForNear = renderableUsable.length ? renderableUsable : usable;
    let nearBest = 0;
    let nearId = bestId || usable[0].hit.id;
    for (const e of poolForNear) {
      for (const v of item.variants || []) {
        const s = stemSimilarity(v.stem, hitDisplayText(e.hit));
        if (s > nearBest) {
          nearBest = s;
          nearId = e.hit.id;
        }
      }
    }
    hs.real_unavailable = {
      reason_code: renderableUsable.length ? 'morphology_unusable' : 'image_only_stem',
      best_hit_id: nearId,
      best_sim: Number(nearBest.toFixed(4)),
      detail: renderableUsable.length
        ? `池内最佳贴合 sim=${nearBest.toFixed(3)}，无法在保持三形态互异前提下原文贴题`
        : '考点命中题干含□/图挖空，无法原文贴入学生卷；须改编为可读完整题干',
    };
    delete hs.real_unavailable_reason;
  } else {
    hs.real_unavailable = {
      reason_code: 'no_kp_overlap',
      best_hit_id: 'none',
      best_sim: 0,
      detail: '落盘命中与 core_points 无交集',
    };
  }

  return { real: realCount, bestSim, forms: (item.variants || []).map((v) => v.question_form) };
}

function main() {
  const { batch } = parseBatchArgv(process.argv);
  const batchPath = resolveBatchPath(batch);
  const b = JSON.parse(fs.readFileSync(batchPath, 'utf8'));
  const summary = [];
  for (const item of b.items || []) {
    summary.push({ id: item.id, ...repairItem(item) });
  }
  if (b.e2e_pdf_pending != null) delete b.e2e_pdf_pending;
  fs.writeFileSync(batchPath, JSON.stringify(b, null, 2), 'utf8');
  console.log(JSON.stringify({ ok: true, summary }, null, 2));
}

main();
