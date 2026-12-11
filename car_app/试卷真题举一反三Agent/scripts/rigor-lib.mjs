/**
 * 最强梯队严谨性共用工具：形态推断、骨架反同型、文本相似、IR↔验算交叉、火花清洗
 */

export const FORM_LABELS = [
  '计算填空',
  '选择判断',
  '几何图形',
  '实际情境',
  '实际问题',
  '规律探究',
  '新定义',
  '程序框图',
  '证明说理',
  '分类讨论',
  '代数变形',
  '综合应用',
];

export const FORM_PREFIX_RE = new RegExp(
  `^(?:${FORM_LABELS.map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})[：:]\\s*`,
);

/** 真题 / 近真题 / 改编 相似度阈值 */
export const SIM_REAL_MIN = 0.22;
export const SIM_NEAR_REAL = 0.18;
export const SIM_ADAPTED_MIN = 0.14;
export const SIM_ADAPTED_FLOOR = 0.08;

export const REAL_UNAVAILABLE_CODES = new Set([
  'no_kp_overlap', // 池中无考点交集
  'image_only_stem', // 命中题干几乎全是图、无法文本贴题
  'license_blocked', // 版权/来源不可用
  'unit_mismatch', // 学段/单元明显不符且无法改编贴合
  'morphology_unusable', // 题型形态无法服务本单元设问
]);

export function normText(s) {
  return String(s || '')
    .replace(/²/g, '^2')
    .replace(/³/g, '^3')
    .replace(/[（）]/g, (m) => (m === '（' ? '(' : ')'))
    .replace(/[，；]/g, ',')
    .replace(/\s+/g, '');
}

/** 去掉形态前缀盖章（推断与相似一律用正文） */
export function stripFormPrefix(stem = '') {
  return String(stem || '').replace(FORM_PREFIX_RE, '').trim();
}

/** 是否用形态前缀盖章（第一梯队禁止） */
export function hasFormPrefixStamp(stem = '') {
  return FORM_PREFIX_RE.test(String(stem || '').trim());
}

/** 清洗火花 display_text：去镜像图 Markdown，保留可比对骨架 */
export function cleanHuohuaText(text = '') {
  return String(text || '')
    .replace(/!\[[^\]]*\]\([^)]+\)/g, '□')
    .replace(/<img[^>]*>/gi, '□')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/<\/?[^>]+>/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

/** 去数字骨架（反同型） */
export function stemSkeleton(stem) {
  return normText(stripFormPrefix(stem))
    .replace(/\d+(?:\.\d+)?(?:\/\d+)?/g, '#')
    .replace(/[a-zA-Z]/g, 'V')
    .replace(/□/g, '#');
}

function bigrams(s) {
  const t = String(s || '');
  if (t.length < 2) return new Set(t ? [t] : []);
  const out = new Set();
  for (let i = 0; i < t.length - 1; i++) out.add(t.slice(i, i + 2));
  return out;
}

export function jaccardBigrams(a, b) {
  const A = bigrams(a);
  const B = bigrams(b);
  if (!A.size && !B.size) return 1;
  if (!A.size || !B.size) return 0;
  let inter = 0;
  for (const x of A) if (B.has(x)) inter++;
  return inter / (A.size + B.size - inter);
}

/** 题干相似（真题忠实度；自动剥前缀 + 清洗火花） */
export function stemSimilarity(a, b) {
  const na = normText(stripFormPrefix(cleanHuohuaText(a)));
  const nb = normText(stripFormPrefix(cleanHuohuaText(b)));
  if (!na || !nb) return 0;
  if (na.includes(nb) || nb.includes(na)) {
    return Math.min(1, Math.max(na.length, nb.length) > 0 ? 0.85 : 0);
  }
  return jaccardBigrams(na, nb);
}

/** 同型克隆：骨架过高相似 */
export function isIsomorphicClone(stemA, stemB, threshold = 0.88) {
  const sa = stemSkeleton(stemA);
  const sb = stemSkeleton(stemB);
  if (sa.length < 12 || sb.length < 12) return false;
  return jaccardBigrams(sa, sb) >= threshold;
}

/** 骨架相似度（改编同源结构） */
export function skeletonSimilarity(stemA, stemB) {
  const sa = stemSkeleton(stemA);
  const sb = stemSkeleton(stemB);
  if (!sa || !sb) return 0;
  return jaccardBigrams(sa, sb);
}

/**
 * 仅依据题干正文推断题目形态（禁止信任形态前缀）
 */
export function inferFormFromStem(stem = '') {
  const t = stripFormPrefix(stem);
  // 正文开场信号（合法教法包装；非「形态标签：」盖章）
  if (/^下列正确的序号|^下列说法正确/.test(t)) return '选择判断';
  if (/^规定[：:]|^规定：/.test(t)) return '新定义';
  if (/^按下列运算规则/.test(t)) return '程序框图';
  if (/^观察下列规律/.test(t)) return '规律探究';
  if (/^请分情况讨论/.test(t)) return '分类讨论';
  if (/请说明理由/.test(t)) return '证明说理';
  if (/^实际生活中/.test(t)) return '实际情境';
  if (/^几何量关系[：:]/.test(t)) return '几何图形';
  if (/^先变形/.test(t)) return '代数变形';
  if (/^综合下列条件/.test(t)) return '综合应用';
  if (/^化简求值[：:]/.test(t)) return '计算填空';

  if (/选择|下列.*正确|填序号|①.*②.*③/.test(t)) return '选择判断';
  if (/定义\s*S\s*\(/.test(t)) return '新定义';
  if (/程序框图|流程图|若为奇数|若为偶数|循环|3x\+1|直到.*为\s*1/.test(t)) return '程序框图';
  if (/新定义|规定.*称为|准同类|完美数|定义[：:].*称为|定义[：:]若/.test(t)) return '新定义';
  if (/观察下列|规律|第\s*n\s*个|写出第|倒推|枚举求|恰好经过/.test(t)) return '规律探究';
  if (/分类讨论|分别讨论|何时|当.*时.*当.*时/.test(t)) return '分类讨论';
  if (/证明|说明理由|说明一般|为什么|恒成立|能否被.*整除|差能否被/.test(t)) {
    return '证明说理';
  }
  if (/商店|利润|成本|售价|租车|公交|手机|校园卡|余额|门票|元\/|件|乘车|扣\s*\d/.test(t)) {
    return '实际情境';
  }
  if (
    /^计算[：:]|化简|求值|求\s*[（(]|已知[^。]{0,40}求|填空|______|用含[^。]{0,16}的代数式|写成只含/.test(
      t,
    )
  ) {
    return '计算填空';
  }
  if (/同类项|待定|系数|无关|作差|交换百位|交换首尾|\(a\+b\)²|\(a-b\)²/.test(t)) {
    return '代数变形';
  }
  if (/如图|见图|阴影|圆环|剪拼|铁皮|跑道|拼成|正方形内/.test(t)) return '几何图形';
  if (/正方形|长方形|圆形|图形/.test(t) && /面积|边长|半径/.test(t)) return '几何图形';
  if (/整式|代数式|已知.*=/.test(t)) return '计算填空';
  return '综合应用';
}

/**
 * 学生卷题干可读性硬约束（交付面）：禁考点泄漏、禁开场灌水、禁□/空占位残缺。
 * 返回错误字符串列表（空=通过）。
 */
export function checkStudentFacingStem(stem = '', tag = '') {
  const errors = [];
  const s = String(stem || '');
  const p = tag ? `${tag} ` : '';

  const leaks = [
    [/考点对齐/, '考点对齐'],
    [/同考点用语/, '同考点用语'],
    [/考点分析/, '考点分析'],
    [/knowledge_path/, 'knowledge_path'],
    [/core_points/, 'core_points'],
    [/kp_audit/, 'kp_audit'],
    [/同型设问/, '同型设问'],
    [/（含字母\s*[xy]）\s*（含字母\s*[xy]）/, '含字母占位堆砌'],
    [/——/, '知识点标题破折号灌入'],
    [/（考点[^）]*）/, '考点脚注'],
  ];
  for (const [re, name] of leaks) {
    if (re.test(s)) errors.push(`${p}题干含内部标记「${name}」（禁止进入学生卷）`);
  }

  const spamPairs = [
    ['请分情况讨论', /请分情况讨论/g],
    ['先变形', /先变形/g],
    ['探究量', /探究量|规定：若满足题设则称为/g],
    ['几何量关系', /几何量关系/g],
    ['实际生活中', /实际生活中/g],
    ['综合下列条件', /综合下列条件/g],
    ['化简求值', /化简求值/g],
    ['观察下列规律', /观察下列规律/g],
  ];
  for (const [name, re] of spamPairs) {
    const n = (s.match(re) || []).length;
    if (n >= 3) errors.push(`${p}题干开场「${name}」重复×${n}（禁止灌水凑形态）`);
  }

  const broken = [
    [/□/, '□占位未填'],
    [/a，其中a[．.]/, '「a，其中a」残缺式'],
    [/已知字母的值\s*，/, '「已知字母的值」无具体值'],
    [/已知\s*，\s*，\s*则/, '「已知，，则」空条件'],
    [/①已知，，则/, '分问空条件'],
    [/②计算：\s*[．.]?\s*(③|$)/, '计算问空式'],
    [/下列正确的序号是①或②/, '无效选择开场套话'],
    [/并写出第 n 项思路：同一规则/, '「同一规则」未给出规则正文'],
  ];
  for (const [re, name] of broken) {
    if (re.test(s)) errors.push(`${p}题干残缺：${name}`);
  }

  const core = s
    .replace(
      /^(化简求值|几何量关系|实际生活中|观察下列规律|规定|按下列运算规则|说明理由|请分情况讨论|先变形[^\n]{0,24}再求值|综合下列条件|下列说法正确的是)[：:，,]?\s*/,
      '',
    )
    .replace(/\n?（考点[^\n]*）\s*$/g, '')
    .replace(/\s+/g, '')
    .trim();
  if (core.length < 18) {
    errors.push(`${p}题干实质信息过短（core=${core.length}），条件/设问不完整`);
  }

  return errors;
}

/** answer_keys 是否被 canonical/answer 覆盖 */
export function keysCoveredByCanonical(answerKeys, canonical, answer) {
  const blob = normText(`${canonical || ''}\n${answer || ''}`);
  const missing = [];
  for (const [k, v] of Object.entries(answerKeys || {})) {
    const raw = String(v || '').trim();
    if (!raw || /^见解析/.test(raw)) continue;
    const parts = raw.split(/[=；;]/).map((x) => normText(x)).filter(Boolean);
    const ok = parts.some((p) => p.length >= 1 && blob.includes(p));
    if (!ok && !blob.includes(normText(raw))) missing.push(`${k}=${raw}`);
  }
  return missing;
}

export function hitDisplayText(hit) {
  if (!hit) return '';
  return cleanHuohuaText(`${hit.title || ''}\n${hit.display_text || hit.content || ''}`);
}

/**
 * 火花命中是否可「文本贴真题」。□ 过多/去占位后过短 → 视为图题残缺，
 * 不得用其 best_sim 强逼 huohua_real，也不得把残缺原文贴进学生卷。
 */
export function isRenderableHuohuaHit(hit) {
  const t = hitDisplayText(hit);
  if (!t) return false;
  const boxes = (t.match(/□/g) || []).length;
  const core = t.replace(/□/g, '').replace(/\s+/g, '');
  if (core.length < 60) return false;
  if (boxes >= 4) return false; // 关键式子被挖空即不可原文贴题
  if (boxes / Math.max(t.length, 1) >= 0.08) return false;
  return true;
}
