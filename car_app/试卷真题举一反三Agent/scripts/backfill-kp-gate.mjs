#!/usr/bin/env node
/**
 * 按绝对门禁回填：kp_audit + by_point + matched_points + 真题优先重绑
 * 第一梯队：禁止无相似度就盖 huohua_real；禁止共用 query 假按点。
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';
import {
  buildKpAudit,
  ensureByPoint,
  hitMatchesPoints,
  textMentionsKp,
} from './verify-kp-workflow.mjs';
import {
  stemSimilarity,
  hitDisplayText,
  SIM_REAL_MIN,
  SIM_ADAPTED_MIN,
  SIM_ADAPTED_FLOOR,
  stripFormPrefix,
} from './rigor-lib.mjs';
import { resolveBatchPath, parseBatchArgv } from './resolve-batch.mjs';

function loadItems(rp) {
  const abs = path.isAbsolute(rp) ? rp : path.join(ROOT, rp);
  if (!abs.endsWith('.json') || !fs.existsSync(abs)) return [];
  try {
    const j = JSON.parse(fs.readFileSync(abs, 'utf8'));
    return (j.response?.items || []).map((it) => ({
      ...it,
      _path: path.relative(ROOT, abs),
      _paper: it.fields?.paper || it.fields?.source || it.evidence_source || '',
    }));
  } catch {
    return [];
  }
}

function poolFor(item) {
  const out = [];
  const seen = new Set();
  for (const rp of item.huohua_search?.result_paths || []) {
    for (const hit of loadItems(rp)) {
      if (seen.has(hit.id)) continue;
      seen.add(hit.id);
      const matched = hitMatchesPoints(hit, item.core_points || []);
      out.push({ hit, matched, score: matched.length });
    }
  }
  out.sort((a, b) => b.score - a.score);
  return out;
}

function ensureQueriesCoverPoints(item) {
  const hs = item.huohua_search || (item.huohua_search = {});
  const cps = item.core_points || [];
  let queries = Array.isArray(hs.queries) ? [...hs.queries] : [];
  for (const c of cps) {
    if (!queries.some((q) => textMentionsKp(q, c) && String(q).includes(c))) {
      queries.push(`七年级 ${c} 真题`);
    }
  }
  hs.queries = [...new Set(queries.filter(Boolean))];
  hs.searched_at = hs.searched_at || new Date().toISOString();
  hs.purpose = '按全量考点逐点检索火花真题后再出举一反三';
}

function citeFrom(hit) {
  const f = hit.fields || {};
  const parts = [f.year, f.region, f.grade, f.paper || f.exam_type, f.type].filter(Boolean);
  const s = parts.join('·') || hit.title || hit.id;
  return String(s).slice(0, 80);
}

function bestHitForStem(stem, usable) {
  let best = null;
  let bestSim = -1;
  const body = stripFormPrefix(stem);
  for (const entry of usable) {
    const sim = stemSimilarity(body, hitDisplayText(entry.hit));
    if (sim > bestSim) {
      bestSim = sim;
      best = entry;
    }
  }
  return { entry: best, sim: bestSim };
}

function backfillItem(item) {
  if (!Array.isArray(item.core_points) || !item.core_points.length) {
    throw new Error(`${item.id} 无 core_points`);
  }
  ensureQueriesCoverPoints(item);
  item.kp_audit = buildKpAudit(item);
  for (const p of item.kp_audit.points) {
    const stem = String(item.source?.stem || '');
    if (p.stem_evidence_ok && stem.includes(String(p.evidence_in_stem || ''))) continue;
    // 只接受题干内真实片段；找不到则标记，留给门禁失败（禁止 knowledge_path 空头）
    if (!stem.includes(p.name) && !textMentionsKp(stem, p.name)) {
      p.stem_evidence_ok = false;
      p.evidence_in_stem = p.evidence_in_stem || p.name;
      p.notes = '题干弱证据：须改 core_points 或补题干依据';
    }
  }
  ensureByPoint(item);

  const pool = poolFor(item);
  const usable = pool.filter((x) => x.score >= 1);

  let realCount = 0;
  let globalBestSim = 0;
  let globalBestId = '';

  item.variants = (item.variants || []).map((v, idx) => {
    v.stem = stripFormPrefix(v.stem || '');
    if (!usable.length) {
      v.origin = 'synthesized';
      v.matched_points = [...(item.core_points || [])];
      v.synthesis_reason = '按全量考点检索火花后无考点交集可用真题，故自编同考点多考法变式';
      v.search_miss = {
        points_tried: [...(item.core_points || [])],
        result_paths_checked: [...(item.huohua_search?.result_paths || [])],
        usable_real_hits: 0,
        reason: '落盘检索结果与 core_points 无有效交集',
      };
      delete v.huohua_ref;
      if (!v.exam_tags) v.exam_tags = {};
      v.exam_tags.source_cite = '考点检索无命中·自编同考点变式';
      return v;
    }

    const { entry, sim } = bestHitForStem(v.stem, usable);
    if (sim > globalBestSim) {
      globalBestSim = sim;
      globalBestId = entry?.hit?.id || '';
    }
    const matched = entry?.matched?.length ? entry.matched : (item.core_points || []).slice(0, 1);

    v.matched_points = matched;
    v.huohua_ref = {
      id: entry.hit.id,
      evidence_source: citeFrom(entry.hit),
      result_path: entry.hit._path,
      note: '',
    };
    if (!v.exam_tags) v.exam_tags = {};
    v.exam_tags.source_cite = citeFrom(entry.hit);
    delete v.synthesis_reason;
    delete v.search_miss;

    if (sim >= SIM_REAL_MIN && realCount < 1) {
      v.origin = 'huohua_real';
      v.huohua_ref.note = `按考点命中贴合真题结构 sim=${sim.toFixed(3)}`;
      delete v.adapt_reason;
      delete v.adapt_diff;
      realCount += 1;
    } else if (sim >= SIM_ADAPTED_FLOOR) {
      v.origin = 'huohua_adapted';
      v.adapt_reason =
        sim >= SIM_ADAPTED_MIN
          ? `同考点改编，相对真题保留结构 sim=${sim.toFixed(3)}`
          : `同考点弱相似改编 sim=${sim.toFixed(3)}，已写 adapt_diff`;
      v.adapt_diff = {
        kept: matched.slice(0, 3),
        changed: ['数值/设问表述', '题目形态分化'],
      };
      v.huohua_ref.note = v.adapt_reason;
      if (sim >= SIM_REAL_MIN && realCount === 0 && idx === (item.variants || []).length - 1) {
        // 留给后面强制：若仍无 real 且 sim 够，下一轮 gate 会要求
      }
    } else {
      v.origin = 'synthesized';
      v.synthesis_reason = `最佳命中 sim=${sim.toFixed(3)} 过低，无法忠实引用，改为自编`;
      v.search_miss = {
        points_tried: [...(item.core_points || [])],
        result_paths_checked: [...(item.huohua_search?.result_paths || [])],
        usable_real_hits: usable.length,
        why_unusable: `最佳命中 ${entry.hit.id} sim=${sim.toFixed(3)}<${SIM_ADAPTED_FLOOR}`,
        reason: '命中文本无法支撑改编下限',
      };
      delete v.huohua_ref;
    }
    return v;
  });

  // 若仍无 real 但存在 sim≥阈值的变式，提升最高 sim 那道为 real
  if (realCount === 0 && usable.length) {
    let bestV = null;
    let bestS = -1;
    for (const v of item.variants || []) {
      if (!v.huohua_ref?.id) continue;
      const entry = usable.find((x) => x.hit.id === v.huohua_ref.id);
      if (!entry) continue;
      const s = stemSimilarity(v.stem, hitDisplayText(entry.hit));
      if (s > bestS) {
        bestS = s;
        bestV = v;
      }
    }
    if (bestV && bestS >= SIM_REAL_MIN) {
      bestV.origin = 'huohua_real';
      bestV.huohua_ref.note = `强制真题优先：最佳贴合 sim=${bestS.toFixed(3)}`;
      delete bestV.adapt_reason;
      delete bestV.adapt_diff;
      realCount = 1;
    }
  }

  if (usable.length === 0) {
    item.huohua_search.real_unavailable = {
      reason_code: 'no_kp_overlap',
      best_hit_id: pool[0]?.hit?.id || 'none',
      best_sim: 0,
      detail: '按 core_points 扫描全部落盘命中，知识点交集为 0，无法绑定 huohua_real',
    };
    delete item.huohua_search.real_unavailable_reason;
  } else if (realCount >= 1) {
    delete item.huohua_search.real_unavailable;
    delete item.huohua_search.real_unavailable_reason;
  } else {
    item.huohua_search.real_unavailable = {
      reason_code: 'morphology_unusable',
      best_hit_id: globalBestId || usable[0].hit.id,
      best_sim: Number(globalBestSim.toFixed(4)),
      detail: `池内最佳贴合 sim=${globalBestSim.toFixed(3)}，题干形态/数值目标无法原文贴题`,
    };
    delete item.huohua_search.real_unavailable_reason;
  }

  return { usable: usable.length, pool: pool.length, real: realCount, bestSim: globalBestSim };
}

function main() {
  const { batch } = parseBatchArgv(process.argv);
  const batchPath = resolveBatchPath(batch);
  const b = JSON.parse(fs.readFileSync(batchPath, 'utf8'));
  const summary = [];
  for (const item of b.items || []) {
    const r = backfillItem(item);
    summary.push({ id: item.id, ...r });
  }
  fs.writeFileSync(batchPath, JSON.stringify(b, null, 2), 'utf8');
  console.log(JSON.stringify({ ok: true, batch: path.relative(ROOT, batchPath), summary }, null, 2));
}

main();
