#!/usr/bin/env node
/**
 * 有道智云精品题库搜题
 * Usage:
 *   node scripts/youdao-search.mjs --mode img --file path/to.jpg [--out out.json]
 *   node scripts/youdao-search.mjs --mode text --q "题干文本" [--out out.json]
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { randomUUID } from 'node:crypto';
import { ROOT, requireYoudaoEnv, stripHtml } from './lib.mjs';

const API = 'https://openapi.youdao.com/ocrquestionapi';

function parseArgs(argv) {
  const out = { mode: 'img', file: '', q: '', out: '' };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--mode') out.mode = argv[++i];
    else if (a === '--file') out.file = argv[++i];
    else if (a === '--q') out.q = argv[++i];
    else if (a === '--out') out.out = argv[++i];
  }
  return out;
}

function truncateInput(q) {
  const s = String(q);
  if (s.length <= 20) return s;
  return s.slice(0, 10) + String(s.length) + s.slice(-10);
}

function signV2({ appKey, appSecret, q, salt, curtime }) {
  const input = truncateInput(q);
  return crypto
    .createHash('sha256')
    .update(appKey + input + salt + curtime + appSecret)
    .digest('hex');
}

async function search({ mode, qPayload }) {
  const { appKey, appSecret } = requireYoudaoEnv();
  const salt = randomUUID();
  const curtime = String(Math.floor(Date.now() / 1000));
  const sign = signV2({ appKey, appSecret, q: qPayload, salt, curtime });

  const body = new URLSearchParams({
    q: qPayload,
    appKey,
    salt,
    curtime,
    sign,
    signType: 'v2',
    type: '1',
    searchType: mode === 'text' ? 'text' : 'img',
  });

  const res = await fetch(API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  });
  const json = await res.json();
  return json;
}

function normalize(json) {
  const errorCode = String(json?.errorCode ?? '');
  const text = json?.data?.text ?? '';
  const questions = (json?.data?.questions || []).map((item, i) => ({
    index: i + 1,
    id: item.id || '',
    content: stripHtml(item.content || ''),
    answer: stripHtml(item.answer || ''),
    analysis: stripHtml(item.analysis || ''),
    knowledge: item.knowledge || '',
    raw_content: item.content || '',
  }));
  return {
    ok: errorCode === '0',
    errorCode,
    ocr_text: text,
    questions,
    raw: json,
  };
}

async function main() {
  const args = parseArgs(process.argv);
  let qPayload = '';

  if (args.mode === 'text') {
    qPayload = args.q || '';
    if (!qPayload) throw new Error('text 模式需要 --q');
  } else {
    if (!args.file) throw new Error('img 模式需要 --file');
    const abs = path.isAbsolute(args.file) ? args.file : path.join(ROOT, args.file);
    if (!fs.existsSync(abs)) throw new Error(`文件不存在: ${abs}`);
    const buf = fs.readFileSync(abs);
    if (buf.length > 1024 * 1024) {
      console.warn('警告: 图片超过 1MB，有道接口可能拒绝，建议压缩后重试');
    }
    qPayload = buf.toString('base64');
  }

  const json = await search({ mode: args.mode, qPayload });
  const normalized = normalize(json);

  const outPath = args.out
    ? path.isAbsolute(args.out)
      ? args.out
      : path.join(ROOT, args.out)
    : null;

  if (outPath) {
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, JSON.stringify(normalized, null, 2), 'utf8');
    console.log(JSON.stringify({ ok: normalized.ok, errorCode: normalized.errorCode, saved: outPath, count: normalized.questions.length }));
  } else {
    // 不打印 raw 以免刷屏；需要完整时用 --out
    const { raw, ...rest } = normalized;
    console.log(JSON.stringify(rest, null, 2));
  }

  if (!normalized.ok) process.exitCode = 2;
}

main().catch((err) => {
  console.error(String(err?.stack || err));
  process.exit(1);
});
