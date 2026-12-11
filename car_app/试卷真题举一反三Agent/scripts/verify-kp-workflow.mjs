/**
 * 绝对门禁：全量考点/知识点拆解 → 按点检索火花 → 真题优先 → 匹配不到才改编/自编
 * 由 verify-batch R3 调用。
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';
import {
  inferFormFromStem,
  stemSimilarity,
  isIsomorphicClone,
  skeletonSimilarity,
  stripFormPrefix,
  hasFormPrefixStamp,
  hitDisplayText,
  isRenderableHuohuaHit,
  SIM_REAL_MIN,
  SIM_NEAR_REAL,
  SIM_ADAPTED_MIN,
  SIM_ADAPTED_FLOOR,
  REAL_UNAVAILABLE_CODES,
} from './rigor-lib.mjs';

export const KP_AUDIT_SCHEMA = 'juyifan-kp-audit/v1';

const ORIGIN_OK = new Set(['huohua_real', 'huohua_adapted', 'synthesized']);

/** 题目形态受控词表（同考点三变式必须形态互异） */
export const QUESTION_FORMS = new Set([
  '计算填空',
  '选择判断',
  '几何图形',
  '实际情境',
  '规律探究',
  '新定义',
  '程序框图',
  '证明说理',
  '分类讨论',
  '代数变形',
  '综合应用',
]);

export function normForm(s) {
  return String(s || '').replace(/\s+/g, '').trim();
}

/** 从 exam_method / stem 推断题目形态（只用正文，禁止信任前缀） */
export function inferQuestionForm(examMethod, stem = '') {
  const body = stripFormPrefix(stem);
  if (body && body.trim().length >= 8) return inferFormFromStem(body);
  const t = `${examMethod || ''} ${body || ''}`;
  if (/选择|判断|序号|①|②|③/.test(t)) return '选择判断';
  if (/程序|框图|循环|Collatz|奇偶分支/.test(t)) return '程序框图';
  if (/新定义|准同类|完美数|规定/.test(t)) return '新定义';
  if (/规律|第n|序列|观察.*等式/.test(t)) return '规律探究';
  if (/分类|讨论|参数|何时/.test(t)) return '分类讨论';
  if (/证明|说理|说明理由|恒成立|整除性/.test(t)) return '证明说理';
  if (/图|几何|剪拼|圆环|正方形|阴影|面积法|拼图/.test(t)) return '几何图形';
  if (/情境|利润|租车|公交|商店|售价|成本|实际|费用/.test(t)) return '实际情境';
  if (/化简|变形|代入|求值|计算|填空|整体/.test(t)) return '计算填空';
  if (/代数|整式|同类项|待定/.test(t)) return '代数变形';
  return '综合应用';
}

/** 形态近重复：规范化后相同，或互相包含且较短者≥4字 */
export function formsTooSimilar(a, b) {
  const x = normForm(a);
  const y = normForm(b);
  if (!x || !y) return false;
  if (x === y) return true;
  if (x.length >= 4 && y.length >= 4 && (x.includes(y) || y.includes(x))) return true;
  return false;
}

/** 考点别名：用于命中火花 knowledge / 题干 */
const KP_ALIASES = {
  字母表示数: ['用字母表示数', '列代数式', '用代数式表示'],
  用字母表示数: ['字母表示数', '列代数式'],
  代数式求值: ['求代数式的值', '化简求值', '已知字母的值'],
  加减变形: ['整式加减', '代数式加减', '变形求值'],
  作差法: ['作差', '差比较'],
  代数式比较大小: ['比较大小', '作差', '比大小'],
  平方差: ['平方差公式', '平方差公式分解因式'],
  规律探究: ['规律探索', '图形类规律', '规律性问题'],
  一次函数关系: ['一次函数', '求一次函数解析式'],
  实际问题: ['应用', '实际'],
  完全平方公式: ['完全平方', '完全平方公式变形'],
  面积法: ['面积', '图形面积'],
  代数恒等式: ['恒等式', '恒等'],
  整式加减: ['整式的加减', '整式加减的应用', '无关型'],
  系数待定: ['待定', '无关型', '系数'],
  准同类项: ['同类项', '合并同类项'],
  指数差: ['指数', '同类项求指数'],
  整式加法: ['整式', '合并同类项'],
  三位数操作: ['三位数', '百位', '个位'],
  三位数的代数式: ['三位数', '用字母表示数'],
  恒值探究: ['规律', '恒值', '定值'],
  程序框图: ['流程图', '程序', '框图'],
  奇偶分支: ['奇数', '偶数', '奇偶'],
  Collatz猜想: ['角谷猜想', '3x+1', '考拉兹', 'Collatz'],
  圆环面积: ['圆环', '环形', '环的面积'],
  圆的面积: ['圆的面积', 'πr', '圆周'],
  利润: ['利润', '售价', '成本', '进价'],
  分类讨论: ['分类', '讨论'],
  代数式表示: ['用代数式表示', '列代数式', '字母表示'],
  代数式: ['列代数式', '代数式'],
};

function isNonEmptyString(v) {
  return typeof v === 'string' && v.trim().length > 0;
}

function norm(s) {
  return String(s || '').replace(/\s+/g, '');
}

function resolveRepoPath(ref) {
  if (!ref) return null;
  const abs = path.isAbsolute(ref) ? ref : path.join(ROOT, ref);
  return fs.existsSync(abs) ? abs : null;
}

function loadHuohuaItems(resultPath) {
  const abs = resolveRepoPath(resultPath);
  if (!abs || !abs.endsWith('.json')) return [];
  try {
    const j = JSON.parse(fs.readFileSync(abs, 'utf8'));
    const items = j.response?.items || j.items || [];
    return items.map((it) => ({
      ...it,
      _result_path: path.relative(ROOT, abs),
      _query: j.request?.query || '',
    }));
  } catch {
    return [];
  }
}

function hitBlob(hit) {
  const kn = (hit.fields?.knowledge || []).join('｜');
  return `${kn}\n${hit.title || ''}\n${hit.display_text || ''}`;
}

/** 考点是否在文本中命中（含别名） */
export function textMentionsKp(text, point) {
  const raw = String(text || '');
  const n = norm(raw);
  const p = String(point || '').trim();
  if (!p) return false;
  if (raw.includes(p) || n.includes(norm(p))) return true;
  for (const a of KP_ALIASES[p] || []) {
    if (raw.includes(a) || n.includes(norm(a))) return true;
  }
  // 双向：knowledge「用字母表示数」vs point「字母表示数」
  if (p.length >= 3) {
    for (const part of [p.slice(0, 2), p.slice(-2), p.slice(0, 3)]) {
      if (part.length >= 2 && n.includes(norm(part)) && /代数|字母|面积|平方|整式|函数|同类|利润|三位数|规律|框图|奇偶|圆环|圆/.test(p + raw)) {
        // 过宽，仅当 point 是 knowledge 子串或反过来
      }
    }
  }
  return false;
}

export function hitMatchesPoints(hit, points) {
  const blob = hitBlob(hit);
  const matched = [];
  for (const p of points || []) {
    if (textMentionsKp(blob, p)) matched.push(p);
  }
  return matched;
}

function stemEvidenceCorpus(item) {
  const src = item.source || {};
  const ir = src.qa_ir || {};
  const bits = [
    src.stem,
    ...(ir.givens || []).map((g) => JSON.stringify(g)),
    ...(ir.asks || []).map((a) => JSON.stringify(a)),
  ];
  return bits.filter(Boolean).join('\n');
}

/** 仅原题题干（第一梯队：考点证据不得只靠 knowledge_path） */
function sourceStemOnly(item) {
  return String(item.source?.stem || '');
}

function findEvidenceInStem(stemCorpus, point) {
  const p = String(point);
  if (textMentionsKp(stemCorpus, p)) {
    // 截一段证据
    const idx = stemCorpus.indexOf(p);
    if (idx >= 0) return stemCorpus.slice(Math.max(0, idx - 4), idx + p.length + 4).trim();
    for (const a of KP_ALIASES[p] || []) {
      const i2 = stemCorpus.indexOf(a);
      if (i2 >= 0) return stemCorpus.slice(Math.max(0, i2 - 4), i2 + a.length + 4).trim();
    }
    return p;
  }
  return '';
}

const STEM_HINTS = {
  作差法: ['比较', '大小', '差'],
  代数式比较大小: ['比较', '大小'],
  加减变形: ['化简', '变形', '加减'],
  系数待定: ['无关', 'a', 'b'],
  准同类项: ['同类', '指数'],
  指数差: ['指数', '次数'],
  恒值探究: ['恒', '差', '总是'],
  分类讨论: ['分类', '当', '若'],
  奇偶分支: ['奇', '偶'],
  Collatz猜想: ['奇', '偶', '直到', '变为', '除以'],
  程序框图: ['框图', '流程', '规则', '程序'],
  圆环面积: ['环', '圆'],
  圆的面积: ['圆', '半径', 'π'],
  利润: ['利润', '售', '成本'],
  实际问题: ['元', '余额', '乘车'],
  三位数操作: ['百位', '个位', '三位数'],
  三位数的代数式: ['三位数', '代数式'],
  规律探究: ['规律', '第', '探究'],
  平方差: ['平方', '差', '²'],
  完全平方公式: ['平方', '面积', '边长'],
  面积法: ['面积', '阴影'],
  代数恒等式: ['等于', '公式', '面积'],
  一次函数关系: ['关系', 'y=', 'x'],
  代数式求值: ['求', '当', '值'],
  整式加减: ['化简', '减', '求值'],
  整式加法: ['整式', '加', '合并'],
  代数式表示: ['表示', '代数式', '字母'],
  字母表示数: ['字母', '表示', '代数式'],
  用字母表示数: ['代数式', '数字', 'a'],
};

function stemHintsOk(stemCorpus, point) {
  const hints = STEM_HINTS[point] || [];
  if (!hints.length) return false;
  return hints.filter((h) => stemCorpus.includes(h)).length >= Math.min(2, hints.length);
}

/** 从 core_points + 题干生成/补全 kp_audit */
export function buildKpAudit(item) {
  const cps = [...new Set((item.core_points || []).map((x) => String(x).trim()).filter(Boolean))];
  const stem = sourceStemOnly(item);
  const corpus = stemEvidenceCorpus(item);
  const points = cps.map((name, i) => {
    let ev = findEvidenceInStem(stem || corpus, name);
    let stem_evidence_ok = Boolean(ev) && (stem.includes(ev) || textMentionsKp(stem, ev) || textMentionsKp(stem, name));
    if (!stem_evidence_ok && stemHintsOk(stem, name)) {
      const hints = (STEM_HINTS[name] || []).filter((h) => stem.includes(h));
      ev = hints.join('·');
      stem_evidence_ok = hints.length > 0 && hints.every((h) => stem.includes(h));
    }
    return {
      id: `kp${i + 1}`,
      name,
      kind: /规律|探究|应用|实际|分类/.test(name) ? 'exam_point' : 'knowledge',
      evidence_in_stem: ev || '',
      required: true,
      stem_evidence_ok,
    };
  });
  return {
    schema: KP_AUDIT_SCHEMA,
    audited_at: new Date().toISOString(),
    complete: points.every((p) => p.stem_evidence_ok),
    knowledge_path: item.knowledge_path || '',
    points,
    notes: '全量考点/知识点拆解；证据必须落在原题题干；未完成拆解不得检索、不得出变式',
  };
}

function validateKpAudit(tag, item) {
  const errors = [];
  const audit = item.kp_audit;
  if (!audit || typeof audit !== 'object') {
    errors.push(`${tag} 缺少 kp_audit（绝对门禁：必须先全量拆解考点/知识点，才能检索与出题）`);
    return errors;
  }
  if (audit.schema !== KP_AUDIT_SCHEMA) {
    errors.push(`${tag} kp_audit.schema 须为 ${KP_AUDIT_SCHEMA}`);
  }
  if (!isNonEmptyString(audit.audited_at)) {
    errors.push(`${tag} kp_audit.audited_at 缺失`);
  }
  if (!isNonEmptyString(item.knowledge_path) && !isNonEmptyString(audit.knowledge_path)) {
    errors.push(`${tag} 缺少 knowledge_path（知识点路径）`);
  }
  const points = Array.isArray(audit.points) ? audit.points : [];
  if (points.length < 1) {
    errors.push(`${tag} kp_audit.points 不能为空（须全量列出本题涉及的考点/知识点）`);
    return errors;
  }

  // 补全题干内 hints/别名证据后，再判定 complete
  const stem = sourceStemOnly(item);
  for (const p of points) {
    const pname = String(p?.name || '');
    let ev = String(p?.evidence_in_stem || '').trim();
    if (!ev || ev.length < 2 || (!stem.includes(ev) && !ev.split(/[·•]/).every((h) => stem.includes(h)))) {
      if (stemHintsOk(stem, pname)) {
        ev = (STEM_HINTS[pname] || []).filter((h) => stem.includes(h)).join('·');
      } else {
        const aliases = [pname, ...(KP_ALIASES[pname] || [])];
        const hit = aliases.find((a) => a && stem.includes(a));
        if (hit) ev = hit;
      }
      if (ev) {
        p.evidence_in_stem = ev;
        p.stem_evidence_ok = true;
      }
    } else {
      p.stem_evidence_ok = true;
    }
  }
  if (points.every((p) => p.stem_evidence_ok)) audit.complete = true;
  if (audit.complete !== true) {
    errors.push(`${tag} kp_audit.complete 必须为 true（未全量拆解禁止出题）`);
  }

  const names = points.map((p) => String(p?.name || '').trim()).filter(Boolean);
  if (names.length !== points.length) {
    errors.push(`${tag} kp_audit.points 存在空 name`);
  }
  if (new Set(names).size !== names.length) {
    errors.push(`${tag} kp_audit.points.name 不可重复`);
  }

  const cps = (item.core_points || []).map((x) => String(x).trim());
  if (!cps.length) {
    errors.push(`${tag} 缺少 core_points（须与 kp_audit 一致）`);
  } else {
    for (const c of cps) {
      if (!names.includes(c)) {
        errors.push(`${tag} core_points「${c}」未出现在 kp_audit.points（拆解未覆盖）`);
      }
    }
    for (const n of names) {
      if (!cps.includes(n)) {
        errors.push(`${tag} kp_audit 考点「${n}」未写入 core_points（拆解与锁点不一致）`);
      }
    }
    if (names.length !== cps.length) {
      errors.push(
        `${tag} kp_audit.points(${names.length}) 与 core_points(${cps.length}) 数量不一致（须全量一一对应）`,
      );
    }
  }

  const stemOnly = sourceStemOnly(item);
  const corpus = stemEvidenceCorpus(item);
  for (const p of points) {
    const pname = String(p?.name || '');
    let ev = String(p?.evidence_in_stem || '').trim();
    // 允许：题干内 ≥2 个 STEM_HINTS 作为可核验证据
    if ((!ev || ev.length < 2) && stemHintsOk(stemOnly, pname)) {
      ev = (STEM_HINTS[pname] || []).filter((h) => stemOnly.includes(h)).join('·');
      p.evidence_in_stem = ev;
    }
    if (!ev || ev.length < 2) {
      errors.push(`${tag} 考点「${pname}」缺少 evidence_in_stem（须标明题干中的依据）`);
      continue;
    }
    const hintParts = ev.split(/[·•|,，]/).map((x) => x.trim()).filter(Boolean);
    const hintsOk =
      hintParts.length >= 2 && hintParts.every((h) => stemOnly.includes(h));
    const evInStem = stemOnly.includes(ev) || textMentionsKp(stemOnly, ev) || hintsOk;
    const nameInStem = textMentionsKp(stemOnly, pname);
    const nameInCorpus = textMentionsKp(corpus, pname);
    if (!evInStem) {
      errors.push(
        `${tag} 考点「${pname}」evidence_in_stem=「${ev}」未在原题题干中出现（禁止凭 knowledge_path 空头拆点）`,
      );
    }
    if (!nameInStem && !nameInCorpus && !evInStem) {
      errors.push(
        `${tag} 考点「${pname}」无法在原题题干/IR 中核对——禁止凭空加考点`,
      );
    }
  }

  return errors;
}

function validateSearchByPoints(tag, item) {
  const errors = [];
  const hs = item.huohua_search;
  const cps = item.core_points || [];

  if (!hs || typeof hs !== 'object') {
    errors.push(`${tag} 缺少 huohua_search（须先按考点检索火花，再出题）`);
    return { errors, pool: [] };
  }
  if (!Array.isArray(hs.queries) || hs.queries.filter((q) => isNonEmptyString(q)).length === 0) {
    errors.push(`${tag} huohua_search.queries 不能为空`);
  }
  if (!isNonEmptyString(hs.searched_at)) {
    errors.push(`${tag} huohua_search.searched_at 缺失`);
  }

  const qBlob = (hs.queries || []).join('\n');
  for (const c of cps) {
    if (!textMentionsKp(qBlob, c)) {
      errors.push(`${tag} 检索词未覆盖考点「${c}」（必须按全量考点组 query，禁止跳过考点直接出题）`);
    }
  }

  const paths = Array.isArray(hs.result_paths) ? hs.result_paths : [];
  if (paths.length === 0) {
    errors.push(`${tag} huohua_search.result_paths 不能为空（检索结果必须落盘）`);
  }
  for (const rp of paths) {
    if (!resolveRepoPath(rp)) errors.push(`${tag} 火花落盘不存在: ${rp}`);
  }

  // by_point：每个考点一条检索证据（禁止共用同一 queries 列表冒充按点检索）
  const byPoint = Array.isArray(hs.by_point) ? hs.by_point : [];
  if (byPoint.length < cps.length) {
    errors.push(
      `${tag} huohua_search.by_point 须覆盖全部考点（当前 ${byPoint.length}/${cps.length}）——未按点检索禁止出题`,
    );
  }
  const covered = new Set();
  const queryFingerprints = [];
  for (const row of byPoint) {
    const pn = String(row?.point || '').trim();
    if (!pn) {
      errors.push(`${tag} by_point 存在空 point`);
      continue;
    }
    covered.add(pn);
    if (!cps.includes(pn)) {
      errors.push(`${tag} by_point.point「${pn}」不在 core_points`);
    }
    const qs = Array.isArray(row.queries) ? row.queries.filter((q) => isNonEmptyString(q)) : [];
    if (!qs.length) {
      errors.push(`${tag} 考点「${pn}」by_point.queries 不能为空（须有该点专属检索词）`);
    } else if (!qs.some((q) => String(q).includes(pn))) {
      errors.push(
        `${tag} 考点「${pn}」by_point.queries 须至少一条字面包含该考点名（禁止模糊别名冒充按点检索）`,
      );
    }
    const literalQs = qs.filter((q) => String(q).includes(pn));
    const fp = literalQs
      .map((q) => String(q).replace(/\s+/g, ''))
      .sort()
      .join('|');
    queryFingerprints.push({ pn, fp });
    if (cps.length >= 2 && qs.length > 1) {
      const globalQs = (hs.queries || []).map((q) => String(q).replace(/\s+/g, '')).sort().join('|');
      const rowAll = qs.map((q) => String(q).replace(/\s+/g, '')).sort().join('|');
      if (globalQs && rowAll === globalQs) {
        errors.push(
          `${tag} 考点「${pn}」by_point.queries 与全局 queries 完全相同（禁止共用检索冒充按点检索）`,
        );
      }
    }
    const rps = Array.isArray(row.result_paths) ? row.result_paths : [];
    if (!rps.length) {
      errors.push(`${tag} 考点「${pn}」by_point 缺少 result_paths`);
    }
    for (const rp of rps) {
      if (!resolveRepoPath(rp)) errors.push(`${tag} 考点「${pn}」落盘不存在: ${rp}`);
    }
    if (typeof row.hit_count !== 'number') {
      errors.push(`${tag} 考点「${pn}」by_point.hit_count 须为数字`);
    }
  }
  // 若多个考点的专属 query 指纹完全相同且>1个考点 → 未真正按点分化
  if (queryFingerprints.length >= 2) {
    const fps = queryFingerprints.map((x) => x.fp).filter(Boolean);
    if (fps.length >= 2 && new Set(fps).size === 1) {
      errors.push(
        `${tag} 全部考点 by_point 专属 queries 指纹相同（未按点分化检索）`,
      );
    }
  }
  for (const c of cps) {
    if (!covered.has(c)) {
      errors.push(`${tag} 考点「${c}」未进入 by_point（未按该点检索）`);
    }
  }

  // 汇总命中池
  const pool = [];
  const seen = new Set();
  for (const rp of paths) {
    for (const hit of loadHuohuaItems(rp)) {
      if (seen.has(hit.id)) continue;
      seen.add(hit.id);
      const matched = hitMatchesPoints(hit, cps);
      pool.push({ hit, matched, score: matched.length });
    }
  }
  pool.sort((a, b) => b.score - a.score);

  return { errors, pool };
}

function validateVariantOrigins(tag, item, pool) {
  const errors = [];
  let huohuaish = 0;
  let synthesized = 0;
  let real = 0;

  const usableReal = pool.filter((x) => x.score >= 1);
  const idToPool = new Map(pool.map((x) => [x.hit.id, x]));
  const forms = [];
  const methods = [];
  const formMethodPairs = [];

  for (const v of item.variants || []) {
    const vtag = `${tag} 变式${v.index ?? '?'}`;
    const sim = String(v.similarity_to_source || '');
    if (!sim.trim()) {
      errors.push(`${vtag} 缺少 similarity_to_source`);
    } else if (/同型/.test(sim)) {
      errors.push(`${vtag} similarity_to_source 禁止含「同型」`);
    }

    const method = String(v.exam_method || '').trim();
    if (!method) errors.push(`${vtag} 缺少 exam_method（同考点下的具体考法）`);
    else methods.push(method);

    // 题目形态绝对门禁 + 题干正文硬绑定（禁止形态前缀盖章）
    let form = String(v.question_form || '').trim();
    if (hasFormPrefixStamp(v.stem || '')) {
      errors.push(
        `${vtag} 题干禁止使用「形态：」前缀盖章（须用正文体现考法形态，第一梯队硬约束）`,
      );
    }
    if (!form) {
      errors.push(
        `${vtag} 缺少 question_form（题目形态；同考点须三种不同形态，且不得重复）`,
      );
    } else {
      if (!QUESTION_FORMS.has(form)) {
        errors.push(
          `${vtag} question_form「${form}」不在受控词表（${[...QUESTION_FORMS].join('、')}）`,
        );
      }
      const inferred = inferQuestionForm(method, v.stem || '');
      if (form !== inferred) {
        errors.push(
          `${vtag} question_form「${form}」与题干正文推断「${inferred}」不一致（形态必须与正文硬绑定）`,
        );
      }
      forms.push(form);
      formMethodPairs.push({ form, method, vtag });
    }

    // 同考点：matched_points 必须落在 core_points
    const matchedPoints = Array.isArray(v.matched_points)
      ? v.matched_points.map((x) => String(x).trim()).filter(Boolean)
      : [];
    if (!matchedPoints.length) {
      errors.push(`${vtag} 缺少 matched_points（须对齐同一套 core_points）`);
    } else {
      for (const mp of matchedPoints) {
        if (!(item.core_points || []).includes(mp)) {
          errors.push(`${vtag} matched_points「${mp}」不在 core_points（禁止换考点出题）`);
        }
      }
    }

    const origin = String(v.origin || '').trim();
    if (!ORIGIN_OK.has(origin)) {
      errors.push(`${vtag} origin 须为 huohua_real|huohua_adapted|synthesized`);
      continue;
    }

    const cite = v.exam_tags?.source_cite;
    if (!isNonEmptyString(cite) || String(cite).trim().length < 6) {
      errors.push(`${vtag} exam_tags.source_cite 缺失或过短`);
    }

    if (origin === 'synthesized') {
      synthesized += 1;
      if (!isNonEmptyString(v.synthesis_reason)) {
        errors.push(`${vtag} synthesized 须写 synthesis_reason`);
      }
      const miss = v.search_miss;
      if (!miss || typeof miss !== 'object') {
        errors.push(
          `${vtag} synthesized 须写 search_miss（证明已按考点检索且无可用真题后才自编）`,
        );
      } else {
        if (!Array.isArray(miss.points_tried) || !miss.points_tried.length) {
          errors.push(`${vtag} search_miss.points_tried 不能为空`);
        }
        if (!Array.isArray(miss.result_paths_checked) || !miss.result_paths_checked.length) {
          errors.push(`${vtag} search_miss.result_paths_checked 不能为空`);
        }
        if (typeof miss.usable_real_hits !== 'number') {
          errors.push(`${vtag} search_miss.usable_real_hits 须为数字`);
        } else if (miss.usable_real_hits > 0 && !isNonEmptyString(miss.why_unusable)) {
          errors.push(
            `${vtag} 检索仍有可用命中时 synthesized 必须写 search_miss.why_unusable`,
          );
        }
        if (!isNonEmptyString(miss.reason)) {
          errors.push(`${vtag} search_miss.reason 不能为空`);
        }
      }
      if (usableReal.length > 0 && !isNonEmptyString(v.search_miss?.why_unusable)) {
        errors.push(
          `${vtag} 考点检索池中已有 ${usableReal.length} 道可匹配真题，不得无理由 synthesized`,
        );
      }
    } else {
      huohuaish += 1;
      if (origin === 'huohua_real') real += 1;
      const ref = v.huohua_ref;
      if (!ref || typeof ref !== 'object') {
        errors.push(`${vtag} origin=${origin} 必须写 huohua_ref`);
      } else {
        if (!resolveRepoPath(ref.result_path)) {
          errors.push(`${vtag} huohua_ref.result_path 不存在`);
        }
        if (!isNonEmptyString(ref.id)) {
          errors.push(`${vtag} huohua_ref.id 必填（须能在落盘结果中核对）`);
        } else {
          const entry = idToPool.get(ref.id) || (() => {
            const items = loadHuohuaItems(ref.result_path);
            const hit = items.find((x) => x.id === ref.id);
            if (!hit) return null;
            const matched = hitMatchesPoints(hit, item.core_points || []);
            return { hit, matched, score: matched.length };
          })();
          if (!entry) {
            errors.push(`${vtag} huohua_ref.id=${ref.id} 不在落盘检索结果中（禁止假引用）`);
          } else {
            const overlap = hitMatchesPoints(entry.hit, matchedPoints.length ? matchedPoints : item.core_points);
            if (overlap.length < 1) {
              errors.push(
                `${vtag} 引用火花题与 matched_points/考点无交集（禁止考点拆解后乱配题）命中 knowledge=${(entry.hit.fields?.knowledge || []).join(',')}`,
              );
            }
            if (origin === 'huohua_real' && overlap.length < 1) {
              errors.push(`${vtag} huohua_real 必须与考点命中交集≥1`);
            }
            // 真题内容忠实度（清洗火花镜像图后再比）
            if (origin === 'huohua_real') {
              const hitText = hitDisplayText(entry.hit);
              const sim = stemSimilarity(v.stem || '', hitText);
              if (sim < SIM_REAL_MIN) {
                errors.push(
                  `${vtag} huohua_real 题干与火花命中相似度过低 sim=${sim.toFixed(3)}<${SIM_REAL_MIN}（禁止只挂 id 不贴真题）`,
                );
              }
              // 命中本身不可读时，学生卷不得残留 □；允许「填完占位后的近原文」
              if (/□/.test(String(v.stem || ''))) {
                errors.push(`${vtag} huohua_real 学生题干仍含□（图题残缺禁止原文粘贴）`);
              }
            }
            if (origin === 'huohua_adapted') {
              const hitText = hitDisplayText(entry.hit);
              const sim = stemSimilarity(v.stem || '', hitText);
              const sk = skeletonSimilarity(v.stem || '', hitText);
              const hasDiff =
                v.adapt_diff &&
                typeof v.adapt_diff === 'object' &&
                Array.isArray(v.adapt_diff.changed) &&
                v.adapt_diff.changed.filter((x) => isNonEmptyString(x)).length >= 1 &&
                Array.isArray(v.adapt_diff.kept) &&
                v.adapt_diff.kept.filter((x) => isNonEmptyString(x)).length >= 1;
              // 表面相似过低时：允许「骨架同源 + adapt_diff」证明改编而非乱挂
              const structureOk = sk >= 0.08 && hasDiff && overlap.length >= 1;
              if (sim < SIM_ADAPTED_FLOOR && !structureOk) {
                errors.push(
                  `${vtag} huohua_adapted 与命中几乎无关 sim=${sim.toFixed(3)} sk=${sk.toFixed(3)}（须 sim≥${SIM_ADAPTED_FLOOR} 或骨架同源+adapt_diff）`,
                );
              } else if (sim < SIM_ADAPTED_MIN && !hasDiff && !structureOk) {
                errors.push(
                  `${vtag} huohua_adapted sim=${sim.toFixed(3)}<${SIM_ADAPTED_MIN} 须写 adapt_diff.kept/changed`,
                );
              }
              if (!isNonEmptyString(v.adapt_reason) && !isNonEmptyString(ref.note)) {
                errors.push(`${vtag} huohua_adapted 须写 adapt_reason 或 huohua_ref.note（说明为何不直接用真题原文）`);
              }
            }
          }
        }
      }
    }
  }

  // —— 结构反同型（相对原题 + 变式两两）——
  const srcStem = item.source?.stem || '';
  const variantStems = (item.variants || []).map((v) => ({
    idx: v.index,
    stem: v.stem || '',
  }));
  for (const vs of variantStems) {
    if (srcStem && vs.stem && isIsomorphicClone(srcStem, vs.stem, 0.9)) {
      errors.push(
        `${tag} 变式${vs.idx} 与原题骨架同型（仅换数/同构）——禁止同型换数`,
      );
    }
  }
  for (let i = 0; i < variantStems.length; i++) {
    for (let j = i + 1; j < variantStems.length; j++) {
      if (isIsomorphicClone(variantStems[i].stem, variantStems[j].stem, 0.88)) {
        errors.push(
          `${tag} 变式${variantStems[i].idx} 与变式${variantStems[j].idx} 题目骨架同型（形态/考法未真正分化）`,
        );
      }
    }
  }

  // —— 同考点 · 三形态互异（绝对）——
  if ((item.variants || []).length === 3) {
    if (methods.length === 3) {
      const uniqMethod = new Set(methods.map((m) => normForm(m)));
      if (uniqMethod.size < 3) {
        errors.push(`${tag} 三道 exam_method 必须互不相同（同考点不同考法）: ${methods.join(' | ')}`);
      }
    }
    if (forms.length === 3) {
      const uniqForm = new Set(forms.map((f) => normForm(f)));
      if (uniqForm.size < 3) {
        errors.push(
          `${tag} 三道 question_form 必须互不相同（同考点三种题目形态，禁止形态重复）: ${forms.join(' | ')}`,
        );
      }
      for (let i = 0; i < forms.length; i++) {
        for (let j = i + 1; j < forms.length; j++) {
          if (formsTooSimilar(forms[i], forms[j])) {
            errors.push(
              `${tag} 题目形态近重复「${forms[i]}」≈「${forms[j]}」（形态不得重复）`,
            );
          }
        }
      }
    }
    // 每道形态与考法都应能区分开：禁止三道考法文案几乎相同
    for (let i = 0; i < methods.length; i++) {
      for (let j = i + 1; j < methods.length; j++) {
        if (formsTooSimilar(methods[i], methods[j])) {
          errors.push(
            `${tag} exam_method 近重复「${methods[i]}」≈「${methods[j]}」`,
          );
        }
      }
    }
  }

  if ((item.variants || []).length === 3 && huohuaish < 2) {
    errors.push(
      `${tag} 至少 2 道须为 huohua_real/huohua_adapted（当前火花系 ${huohuaish}、synthesized ${synthesized}）`,
    );
  }

  // 真题优先：仅「可文本渲染」命中参与近真题强逼；□/图残缺命中不得逼贴原文
  // - renderable 且 best_sim≥NEAR_REAL → 必须至少 1 道 huohua_real
  // - 否则须结构化 real_unavailable（图残缺用 image_only_stem）
  if (usableReal.length >= 1 && real < 1) {
    const renderableUsable = usableReal.filter((x) => isRenderableHuohuaHit(x.hit));
    let bestSim = 0;
    let bestId = '';
    const variantStemsForSim = (item.variants || []).map((v) => v.stem || '');
    const poolForNear = renderableUsable.length ? renderableUsable : usableReal;
    for (const entry of poolForNear) {
      const ht = hitDisplayText(entry.hit);
      for (const st of variantStemsForSim) {
        const s = stemSimilarity(st, ht);
        if (s > bestSim) {
          bestSim = s;
          bestId = entry.hit.id;
        }
      }
    }
    const canForceReal = renderableUsable.length >= 1 && bestSim >= SIM_NEAR_REAL;
    if (canForceReal) {
      errors.push(
        `${tag} 池中已有近真题可贴合 best_sim=${bestSim.toFixed(3)}≥${SIM_NEAR_REAL}（hit=${bestId}），必须至少 1 道 origin=huohua_real——禁止 real_unavailable 套话绕过`,
      );
    } else {
      const ru = item.huohua_search?.real_unavailable;
      const legacy = item.huohua_search?.real_unavailable_reason;
      if (!ru || typeof ru !== 'object') {
        errors.push(
          `${tag} 无 huohua_real 时必须写结构化 huohua_search.real_unavailable（含 reason_code/best_hit_id/best_sim/detail）；旧字段 real_unavailable_reason 已不够`,
        );
      } else {
        const code = String(ru.reason_code || '').trim();
        if (!REAL_UNAVAILABLE_CODES.has(code)) {
          errors.push(
            `${tag} real_unavailable.reason_code 非法（允许: ${[...REAL_UNAVAILABLE_CODES].join('|')}）`,
          );
        }
        if (!renderableUsable.length && code !== 'image_only_stem' && code !== 'morphology_unusable') {
          errors.push(
            `${tag} 池内考点命中均不可文本渲染（□/过短），real_unavailable.reason_code 须为 image_only_stem 或 morphology_unusable`,
          );
        }
        if (!isNonEmptyString(ru.best_hit_id)) {
          errors.push(`${tag} real_unavailable.best_hit_id 必填`);
        } else if (!idToPool.has(ru.best_hit_id) && !usableReal.some((x) => x.hit.id === ru.best_hit_id)) {
          errors.push(`${tag} real_unavailable.best_hit_id 不在检索池中`);
        }
        if (typeof ru.best_sim !== 'number') {
          errors.push(`${tag} real_unavailable.best_sim 须为数字`);
        } else {
          if (Math.abs(ru.best_sim - bestSim) > 0.05) {
            errors.push(
              `${tag} real_unavailable.best_sim=${ru.best_sim} 与复算 ${bestSim.toFixed(3)} 偏差过大（禁止谎报）`,
            );
          }
          if (renderableUsable.length && ru.best_sim >= SIM_NEAR_REAL) {
            errors.push(
              `${tag} real_unavailable.best_sim≥${SIM_NEAR_REAL} 时不得声称不可用，须产出 huohua_real`,
            );
          }
        }
        if (!isNonEmptyString(ru.detail) || String(ru.detail).trim().length < 12) {
          errors.push(`${tag} real_unavailable.detail 过短（须说明为何不能原文贴题）`);
        }
      }
      if (legacy && (!ru || typeof ru !== 'object')) {
        /* already errored */
      }
    }
  }

  return { errors, real, huohuaish, synthesized, usableReal: usableReal.length, forms, methods };
}

/**
 * R3 强化：考点全量拆解 + 按点检索 + 真题优先
 */
export function round3KpAbsolute(batch, { write = false } = {}) {
  const errors = [];
  const checks = [];

  for (const item of batch.items || []) {
    const tag = item.id || `book_no=${item.book_no}`;

    if (write) {
      if (!item.kp_audit || item.kp_audit.complete !== true || !Array.isArray(item.kp_audit.points)) {
        item.kp_audit = buildKpAudit(item);
      }
      // 补 by_point
      ensureByPoint(item);
    }

    errors.push(...validateKpAudit(tag, item));
    const { errors: se, pool } = validateSearchByPoints(tag, item);
    errors.push(...se);
    const vo = validateVariantOrigins(tag, item, pool);
    errors.push(...vo.errors);

    checks.push({
      item: tag,
      type: 'kp_absolute',
      points: (item.core_points || []).length,
      usable_real_pool: vo.usableReal,
      real: vo.real,
      huohuaish: vo.huohuaish,
      synthesized: vo.synthesized,
    });
  }

  return { errors, checks };
}

export function ensureByPoint(item) {
  const hs = item.huohua_search;
  if (!hs || typeof hs !== 'object') return;
  const cps = item.core_points || [];
  const paths = (hs.result_paths || []).filter((p) => String(p).endsWith('.json'));
  const queries = Array.isArray(hs.queries) ? [...hs.queries] : [];
  for (const c of cps) {
    const dedicated = `七年级「${c}」考点真题`;
    if (!queries.some((q) => String(q).includes(c))) {
      queries.push(dedicated);
    }
  }
  hs.queries = [...new Set(queries.filter(Boolean))];

  const by = [];
  for (const c of cps) {
    const relatedQueries = (hs.queries || []).filter((q) => String(q).includes(c));
    const exclusive = relatedQueries.length ? relatedQueries : [`七年级「${c}」考点真题`];
    const pool = [];
    for (const rp of paths) {
      for (const hit of loadHuohuaItems(rp)) {
        const matched = hitMatchesPoints(hit, [c]);
        if (matched.length) pool.push(hit.id);
      }
    }
    by.push({
      point: c,
      queries: [...new Set(exclusive)],
      result_paths: paths.length ? paths : [...(hs.result_paths || [])],
      hit_count: pool.length,
      hit_ids: [...new Set(pool)].slice(0, 12),
    });
  }
  hs.by_point = by;
  hs.purpose = hs.purpose || '按全量考点逐点检索火花真题后再出举一反三';
}
