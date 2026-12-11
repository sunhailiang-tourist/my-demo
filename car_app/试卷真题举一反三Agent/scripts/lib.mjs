import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import dotenv from 'dotenv';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.resolve(__dirname, '..');
export const WORKSPACE = path.join(ROOT, 'workspace');
/** Agent 公共缓存根（R8/R9 等临时产物，不落批次交付目录） */
export const CACHE_ROOT = path.join(ROOT, '.cache');

export function ensureDir(p) {
  fs.mkdirSync(p, { recursive: true });
}

/** 从批次 JSON 得到稳定缓存键，如 数学_七上_第二单元_260910 */
export function batchCacheKey(batchPath) {
  const abs = path.resolve(batchPath);
  const parts = abs.split(path.sep).filter(Boolean);
  const i = parts.lastIndexOf('举一反三');
  if (i >= 4) {
    return parts.slice(i - 4, i).join('_');
  }
  const wi = parts.lastIndexOf('workspace');
  if (wi >= 0 && wi < parts.length - 1) {
    const rest = parts.slice(wi + 1, -1);
    return (rest.length > 4 ? rest.slice(-4) : rest).join('_') || path.parse(abs).name;
  }
  return path.parse(abs).name.replace(/\s+/g, '_');
}

/** kind: r8 | r9 … → .cache/{kind}/{batchKey}/ */
export function cacheDirFor(kind, batchPath, { create = true } = {}) {
  const out = path.join(CACHE_ROOT, kind, batchCacheKey(batchPath));
  if (create) ensureDir(out);
  return out;
}

dotenv.config({ path: path.join(ROOT, '.env') });

/** workspace 批次目录名 */
export const WS_INPUT_DIR = '错题';
export const WS_OUTPUT_DIR = '举一反三';

/**
 * 解析 workspace 路径，定位 错题（输入）与 举一反三（输出）目录。
 * 支持传入：日期批次、错题、举一反三，或 workspace 下任意已存在祖先路径。
 */
export function resolveWorkspaceBatch(userPath) {
  const abs = path.isAbsolute(userPath) ? userPath : path.join(ROOT, userPath);
  const normalized = path.normalize(abs);
  if (!fs.existsSync(normalized)) {
    throw new Error(`路径不存在: ${normalized}`);
  }

  const relToWs = path.relative(WORKSPACE, normalized);
  if (relToWs.startsWith('..') || path.isAbsolute(relToWs)) {
    throw new Error(
      `路径须在 workspace 下，形如 workspace/学科/年级/单元/日期/错题\n收到: ${path.relative(ROOT, normalized)}`,
    );
  }

  const parts = relToWs.split(path.sep).filter(Boolean);
  const base = path.basename(normalized);
  let dateDir;

  if (base === WS_INPUT_DIR) {
    dateDir = path.dirname(normalized);
  } else if (base === WS_OUTPUT_DIR) {
    dateDir = path.dirname(normalized);
  } else if (parts.length >= 4) {
    dateDir = normalized;
  } else {
    throw new Error(
      `请指定到日期批次或「错题」目录，例如 workspace/数学/七上/第一单元/260901\n收到: workspace/${parts.join('/')}`,
    );
  }

  const metaParts = path.relative(WORKSPACE, dateDir).split(path.sep).filter(Boolean);
  if (metaParts.length < 4) {
    throw new Error(`日期批次路径不完整，需 workspace/学科/年级/单元/日期`);
  }

  const [subject, grade, unit, date] = metaParts;
  const inputDir = path.join(dateDir, WS_INPUT_DIR);
  const outputDir = path.join(dateDir, WS_OUTPUT_DIR);

  if (!fs.existsSync(inputDir)) {
    throw new Error(`未找到输入目录: ${path.relative(ROOT, inputDir)}`);
  }

  ensureDir(outputDir);

  return {
    subject,
    grade,
    unit,
    date,
    batch_dir: path.relative(ROOT, dateDir),
    input_dir: inputDir,
    output_dir: outputDir,
    input_rel: path.relative(ROOT, inputDir),
    output_rel: path.relative(ROOT, outputDir),
  };
}

/** 火花 API 基址：HUOHUA_BASE_URL / HUOHUA_API_BASE，默认国内线路 */
export function readHuohuaApiBase() {
  const base =
    process.env.HUOHUA_BASE_URL?.trim() ||
    process.env.HUOHUA_API_BASE?.trim() ||
    'https://api.huohuaapi.cn/v1';
  return base.replace(/\/$/, '');
}

/** 火花数据 token：HUOHUA_KEY / HUOHUA_DATA_TOKEN / ~/.config/huohua/data-token */
export function readHuohuaToken() {
  const fromEnv =
    process.env.HUOHUA_KEY?.trim() ||
    process.env.HUOHUA_DATA_TOKEN?.trim();
  if (fromEnv) return fromEnv;

  const tokenPath = path.join(
    process.env.HOME || process.env.USERPROFILE || '',
    '.config',
    'huohua',
    'data-token',
  );
  if (tokenPath && fs.existsSync(tokenPath)) {
    return fs.readFileSync(tokenPath, 'utf8').trim();
  }
  return null;
}

export function requireHuohuaToken() {
  const token = readHuohuaToken();
  if (!token) {
    throw new Error(
      '未找到火花数据 token。请在项目 .env 设置 HUOHUA_KEY，或写入 ~/.config/huohua/data-token',
    );
  }
  return token;
}

export function stripHtml(html = '') {
  return String(html)
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<\/p>/gi, '\n')
    .replace(/<[^>]+>/g, '')
    .replace(/&nbsp;/g, ' ')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&amp;/g, '&')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}
