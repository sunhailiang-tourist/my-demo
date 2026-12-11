/**
 * 自动定位当前举一反三批次 JSON。
 * 优先级：
 * 1) --batch / BATCH_JSON / 位置参数
 * 2) 环境变量 CURSOR_BATCH / JUYIFANSAN_BATCH
 * 3) workspace 下最近修改的 *_举一反三.json
 * 4) 若传入文件路径落在某批次目录内，则解析该目录
 */
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, WORKSPACE } from './lib.mjs';

function isBatchJson(p) {
  const base = path.basename(p);
  return base.endsWith('_举一反三.json') || /举一反三\.json$/i.test(base);
}

function walkFind(dir, acc = []) {
  if (!fs.existsSync(dir)) return acc;
  let entries;
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return acc;
  }
  for (const ent of entries) {
    if (ent.name === 'node_modules' || ent.name.startsWith('.')) continue;
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) {
      if (ent.name === '_tmp' || ent.name === 'figures' || ent.name === '_huohua') continue;
      walkFind(full, acc);
    } else if (ent.isFile() && isBatchJson(full)) {
      acc.push(full);
    }
  }
  return acc;
}

export function resolveBatchPath(hint) {
  const fromEnv =
    process.env.BATCH_JSON ||
    process.env.JUYIFANSAN_BATCH ||
    process.env.CURSOR_BATCH ||
    '';
  const candidates = [];
  if (hint) candidates.push(hint);
  if (fromEnv) candidates.push(fromEnv);

  for (const c of candidates) {
    if (!c) continue;
    let abs = path.isAbsolute(c) ? c : path.join(ROOT, c);
    if (fs.existsSync(abs) && fs.statSync(abs).isDirectory()) {
      // 目录：找其下举一反三 json
      const found = walkFind(abs).sort(
        (a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs,
      );
      if (found[0]) return found[0];
      // 若是日期目录
      const j = path.join(abs, '举一反三');
      const found2 = walkFind(j);
      if (found2[0]) return found2[0];
    }
    if (fs.existsSync(abs) && fs.statSync(abs).isFile()) {
      if (isBatchJson(abs)) return abs;
      // 落在批次树内
      let dir = path.dirname(abs);
      for (let i = 0; i < 6; i++) {
        const hit = walkFind(dir).filter((p) => p.includes(`${path.sep}举一反三${path.sep}`));
        if (hit.length) {
          hit.sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs);
          return hit[0];
        }
        const parent = path.dirname(dir);
        if (parent === dir) break;
        dir = parent;
      }
    }
  }

  const all = walkFind(WORKSPACE).sort(
    (a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs,
  );
  if (all[0]) return all[0];
  throw new Error(
    '无法自动识别批次：workspace 下未找到 *_举一反三.json。请传入 --batch 或设置 BATCH_JSON',
  );
}

export function batchOutdir(batchPath) {
  return path.dirname(batchPath);
}

export function parseBatchArgv(argv = process.argv) {
  let batch = '';
  let exportPdf = false;
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--batch') batch = argv[++i];
    else if (argv[i] === '--export' || argv[i] === '--finalize') exportPdf = true;
    else if (!argv[i].startsWith('-') && !batch) batch = argv[i];
  }
  return { batch, exportPdf };
}
