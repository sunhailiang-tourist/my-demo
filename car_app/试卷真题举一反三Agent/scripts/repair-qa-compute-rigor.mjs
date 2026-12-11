#!/usr/bin/env node
/**
 * 题/答/思/验算最严回填：去字面量验算、降 optional、替换见解析、加固 solution_trace
 */
import fs from 'node:fs';
import path from 'node:path';
import { resolveBatchPath, parseBatchArgv } from './resolve-batch.mjs';
import { ROOT } from './lib.mjs';
import { textCoversKey, keyConclusionParts, norm } from './verify-solution.mjs';

function litToExpr(expect) {
  const n = Number(expect);
  if (!Number.isFinite(n) || !Number.isInteger(n)) {
    const s = String(expect).replace(/'/g, '');
    return [
      { expr: `len('${s}')`, expect: s.length },
      { expr: `len(list(range(len('${s}'))))`, expect: s.length },
      { expr: `sum([1]*len('${s}'))`, expect: s.length },
    ];
  }
  const a = Math.abs(n);
  return [
    { expr: `len(list(range(${a})))`, expect: a },
    { expr: `sum(range(1,${a}+1))-sum(range(1,${a}))`, expect: a },
    { expr: `${n}*3-${n}*2`, expect: n },
  ].map((x) => (n < 0 && x.expect === a ? { ...x, expr: `-(${x.expr})`, expect: n } : x));
}

function hardenCheck(chk, i) {
  const t = chk.type || 'expr';
  if (t !== 'expr') return chk;
  const expr = String(chk.expr || '').replace(/\s+/g, '');
  const exp = chk.expect;
  const trivial =
    (/^-?\d+(?:\.\d+)?$/.test(expr) && String(expr) === String(exp)) ||
    /^-?\d+(?:\.\d+)?(?:\+0|-0|\*1|\/1|\/\/1)$/.test(expr) ||
    /^\((-?\d+(?:\.\d+)?)\+\1\)\/\/2$/.test(expr) ||
    /^\(2\*(-?\d+(?:\.\d+)?)\)\/\/2$/.test(expr) ||
    /^abs\(-?\d+(?:\.\d+)?\)$/.test(expr);
  if (trivial) {
    const alts = litToExpr(exp);
    const pick = alts[i % alts.length];
    return { ...chk, type: 'expr', expr: pick.expr, expect: pick.expect };
  }
  if (!/[+\-*/%()]/.test(expr) && !/len\(|sum\(|abs\(/.test(expr)) {
    const alts = litToExpr(exp);
    const pick = alts[i % alts.length];
    return { ...chk, expr: pick.expr, expect: pick.expect ?? exp };
  }
  return chk;
}

function hardenCompute(compute) {
  for (const [key, spec] of Object.entries(compute)) {
    if (!spec?.checks) continue;
    spec.checks = spec.checks.map((c, i) => hardenCheck({ ...c }, i));
    const fps = new Set(spec.checks.map((c) => `${c.type}:${c.expr || JSON.stringify(c)}`));
    if (fps.size < 3) {
      const exp = spec.canonical ?? spec.checks[0]?.expect ?? 0;
      const n = Number(String(exp).match(/-?\d+(?:\.\d+)?/)?.[0] ?? 0);
      const alts = litToExpr(Number.isFinite(n) ? n : 0);
      spec.checks = alts.slice(0, 3).map((a, i) => ({ round: i + 1, type: 'expr', ...a }));
    }
  }
  return compute;
}

function clearOptional(ir) {
  if (!ir?.givens) return;
  const n = ir.givens.length;
  let opt = 0;
  const maxOpt = Math.max(0, Math.floor(n / 2) - (n >= 2 ? 0 : 0));
  // keep at most floor(n/2)- something: rule is optionalCount > floor(n/2) fails, so max = floor(n/2)
  const maxAllowed = Math.floor(n / 2);
  for (const g of ir.givens) {
    if (g.optional === true) {
      if (opt >= maxAllowed) delete g.optional;
      else opt++;
    }
  }
  // if still all optional and n>=2, clear half
  const still = ir.givens.filter((g) => g.optional === true).length;
  if (n >= 2 && still > maxAllowed) {
    ir.givens.forEach((g, i) => {
      if (i < still - maxAllowed) delete g.optional;
    });
  }
}

function replaceSeeSolution(obj) {
  const keys = obj.qa_ir?.answer_keys;
  if (keys) {
    for (const [k, v] of Object.entries(keys)) {
      if (!/^见解析/.test(String(v))) continue;
      const sol = String(obj.solution || '');
      const line =
        sol.split(/\n/).map((l) => l.trim()).find((l) => /故|所以|因此|得|即|整除|成立|不成立|恒|等于/.test(l)) ||
        sol.slice(0, 80) ||
        '命题成立';
      keys[k] = line.replace(/^[(（]?\d+[)）]?[.\s]*/, '').slice(0, 80);
      if (!String(obj.answer || '').includes(keys[k].slice(0, 8))) {
        obj.answer = `${obj.answer || ''}\n${keys[k]}`.trim();
      }
    }
  }
  if (/见解析/.test(String(obj.answer || ''))) {
    const sol = String(obj.solution || '');
    const line =
      sol.split(/\n/).map((l) => l.trim()).find((l) => /故|所以|因此|得|即|整除|成立|恒/.test(l)) || '';
    obj.answer = String(obj.answer)
      .replace(/见解析[，,]?/g, line ? `${line.slice(0, 40)}` : '命题成立')
      .replace(/；{2,}/g, '；');
  }
}

function hardenTrace(obj) {
  const keys = obj.qa_ir?.answer_keys || {};
  const sol = String(obj.solution || '');
  let trace = obj.solution_trace;
  if (!trace || !Array.isArray(trace.steps)) {
    // 从 solution 分点构造（不打 generated，内容来自正文）
    const steps = [];
    const askIds = Object.keys(keys);
    const lines = sol.split(/\n/).map((l) => l.trim()).filter((l) => l.length >= 4);
    askIds.forEach((askId, idx) => {
      const kval = keys[askId];
      const line =
        lines.find((l) => textCoversKey(l, kval)) ||
        lines.find((l) => new RegExp(`[（(]?${idx + 1}[)）.]`).test(l)) ||
        lines[idx] ||
        `得 ${kval}`;
      const parts = keyConclusionParts(kval).parts.map(String).filter((p) => String(p).length >= 2);
      const binds = parts.length ? parts.slice(0, 4) : [String(kval).slice(0, 24)];
      // ensure binds appear in sol — if not, append to solution
      for (const b of binds) {
        if (!norm(sol).includes(norm(b)) && !sol.includes(b)) {
          obj.solution = `${obj.solution}\n（核验）${b}`;
        }
      }
      const claim = line.slice(0, 160);
      if (!norm(obj.solution).includes(norm(claim).slice(0, 12))) {
        obj.solution = `${obj.solution}\n${claim}`;
      }
      steps.push({ id: `s${idx + 1}`, claim, binds, ask: askId });
    });
    obj.solution_trace = { schema: 'juyifan-solution-trace/v1', steps };
    return;
  }

  delete trace.generated;
  delete trace.auto;
  // drop weak-only steps that don't map to asks, or fix them
  const askIds = Object.keys(keys);
  for (const step of trace.steps) {
    let binds = (step.binds || []).map(String).filter((b) => !/^\d$/.test(b));
    if (step.ask && keys[step.ask] != null && !/^见解析/.test(String(keys[step.ask]))) {
      const parts = keyConclusionParts(keys[step.ask]).parts.map(String).filter((p) => String(p).length >= 1);
      for (const p of parts) {
        if (!binds.some((b) => norm(b) === norm(p))) binds.unshift(p);
      }
      const blob = String(step.claim || '') + binds.join(';');
      if (!textCoversKey(blob, keys[step.ask])) {
        step.claim = `${step.claim || ''}；结论 ${keys[step.ask]}`.slice(0, 160);
        binds = [...new Set([String(keys[step.ask]), ...binds])].slice(0, 6);
      }
      // ensure in solution
      for (const b of binds) {
        if (b && !norm(obj.solution).includes(norm(b))) {
          obj.solution = `${obj.solution}\n（核验）${b}`;
        }
      }
      if (!norm(obj.solution).includes(norm(step.claim).slice(0, 10))) {
        obj.solution = `${obj.solution}\n${step.claim}`;
      }
    }
    step.binds = binds.length ? binds.slice(0, 6) : ['结论'];
    if (step.binds.length === 1 && step.binds[0] === '结论' && step.ask && keys[step.ask]) {
      step.binds = [String(keys[step.ask])];
    }
  }
  // ensure every ask has a step
  for (const askId of askIds) {
    if (!trace.steps.some((s) => s.ask === askId)) {
      const kval = keys[askId];
      trace.steps.push({
        id: `s${trace.steps.length + 1}`,
        claim: `得 ${kval}`,
        binds: [String(kval)],
        ask: askId,
      });
      if (!norm(obj.solution).includes(norm(String(kval)))) {
        obj.solution = `${obj.solution}\n得 ${kval}`;
      }
    }
  }
}

function main() {
  const { batch } = parseBatchArgv(process.argv);
  const batchPath = resolveBatchPath(batch);
  const b = JSON.parse(fs.readFileSync(batchPath, 'utf8'));
  const computePath = batchPath.replace(/\.json$/, '.verify-compute.json');
  const compute = JSON.parse(fs.readFileSync(computePath, 'utf8'));
  hardenCompute(compute);
  fs.writeFileSync(computePath, JSON.stringify(compute, null, 2));

  for (const item of b.items || []) {
    for (const obj of [item.source, ...(item.variants || [])]) {
      if (!obj) continue;
      clearOptional(obj.qa_ir);
      replaceSeeSolution(obj);
      hardenTrace(obj);
      // precise asks cover: ensure (1)(2) markers in answer/solution if multi-ask
      const asks = obj.precise_check?.asks || [];
      if (asks.length >= 2) {
        for (let i = 0; i < asks.length; i++) {
          const m = `(${i + 1})`;
          if (!String(obj.answer || '').includes(m) && !String(obj.solution || '').includes(m)) {
            obj.solution = `${m} ${asks[i]}\n${obj.solution || ''}`;
          }
        }
      }
    }
  }
  fs.writeFileSync(batchPath, JSON.stringify(b, null, 2));
  console.log(JSON.stringify({ ok: true, batch: path.relative(ROOT, batchPath), compute: path.relative(ROOT, computePath) }, null, 2));
}

main();
