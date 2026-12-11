#!/usr/bin/env node
/**
 * 火花数据 K12 题库检索
 * Usage:
 *   node scripts/huohua-search.mjs --subject czsx --year 2024 --query "一元一次方程应用题"
 *   node scripts/huohua-search.mjs --subject 初中数学 --year 2023 --query "..." --purpose "举一反三" --out _tmp/x.json
 *   node scripts/huohua-search.mjs --subject czsx --year 2024 --query "..." --format json
 *
 * Token: 项目 .env 的 HUOHUA_KEY，或 HUOHUA_DATA_TOKEN / ~/.config/huohua/data-token
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, ensureDir, readHuohuaApiBase, requireHuohuaToken } from './lib.mjs';

const DEFAULT_API_CN = 'https://api.huohuaapi.cn/v1';
const DEFAULT_API_INTL = 'https://api.huohuaapi.com/v1';

function readToken() {
  return requireHuohuaToken();
}

function parseArgs(argv) {
  const out = {
    subject: 'czsx',
    year: new Date().getFullYear(),
    query: '',
    purpose: '江苏数学错题举一反三',
    knowledge: '',
    type: '',
    difficulty: '',
    format: 'markdown',
    out: '',
    apiBase: readHuohuaApiBase(),
    planned: 0,
    current: 0,
  };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--subject') out.subject = argv[++i];
    else if (a === '--year') out.year = Number(argv[++i]);
    else if (a === '--query') out.query = argv[++i];
    else if (a === '--purpose') out.purpose = argv[++i];
    else if (a === '--knowledge') out.knowledge = argv[++i];
    else if (a === '--type') out.type = argv[++i];
    else if (a === '--difficulty') out.difficulty = argv[++i];
    else if (a === '--format') out.format = argv[++i];
    else if (a === '--out') out.out = argv[++i];
    else if (a === '--api') out.apiBase = argv[++i];
  }
  return out;
}

function buildFilters(args) {
  const filters = {
    subject: args.subject,
    year: args.year,
  };
  if (args.knowledge) filters.knowledge = [args.knowledge];
  if (args.type) filters.type = [args.type];
  if (args.difficulty) filters.difficulty_label = [args.difficulty];
  return filters;
}

async function searchOnce({ apiBase, token, body }) {
  const res = await fetch(`${apiBase}/search`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(body),
  });
  const text = await res.text();
  let json;
  try {
    json = JSON.parse(text);
  } catch {
    json = { raw: text, status: res.status };
  }
  return { status: res.status, json };
}

async function searchWithFallback(args) {
  const token = readToken();
  const filters = buildFilters(args);
  if (!args.query?.trim()) throw new Error('需要 --query');

  const body = {
    source: 'k12_questions',
    purpose: args.purpose,
    filters,
    query: args.query.trim(),
  };
  if (args.planned > 0 && args.current > 0) {
    body.search_count = { planned: args.planned, current: args.current };
  }
  if (args.format === 'json') {
    body.return = { format: 'json' };
  }

  let result = await searchOnce({ apiBase: args.apiBase, token, body });
  if (result.status >= 400 || result.json?.error) {
    const alt = args.apiBase.includes('.cn')
      ? DEFAULT_API_INTL
      : DEFAULT_API_CN;
    if (alt !== args.apiBase) {
      result = await searchOnce({ apiBase: alt, token, body });
      result.usedApi = alt;
    }
  } else {
    result.usedApi = args.apiBase;
  }
  return { body, ...result };
}

async function main() {
  const args = parseArgs(process.argv);
  const result = await searchWithFallback(args);

  const payload = {
    ok: result.status >= 200 && result.status < 300 && !result.json?.error,
    status: result.status,
    api: result.usedApi,
    request: result.body,
    response: result.json,
  };

  if (args.out) {
    const outPath = path.isAbsolute(args.out) ? args.out : path.join(ROOT, args.out);
    ensureDir(path.dirname(outPath));
    fs.writeFileSync(outPath, JSON.stringify(payload, null, 2), 'utf8');
    console.log(JSON.stringify({ ok: payload.ok, status: payload.status, saved: outPath }));
  } else if (args.format === 'json' && payload.response?.data) {
    console.log(JSON.stringify(payload.response, null, 2));
  } else if (typeof payload.response === 'string') {
    console.log(payload.response);
  } else if (payload.response?.content) {
    console.log(payload.response.content);
  } else {
    console.log(JSON.stringify(payload, null, 2));
  }

  if (!payload.ok) {
    const code = payload.response?.error?.code;
    if (code === 'model_not_allowed') {
      console.error(
        '火花 token 未开通 k12_questions 数据源。请到 https://huohuaapi.com/console/data-access 检查并开通。',
      );
    } else if (payload.response?.error?.message) {
      console.error(`火花 API 错误: ${payload.response.error.message}`);
    }
    process.exitCode = 2;
  }
}

main().catch((err) => {
  console.error(String(err?.stack || err));
  process.exit(1);
});
