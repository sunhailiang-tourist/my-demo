#!/usr/bin/env node
/** finalize = 自动识别批次 + 九轮门禁 + 导出 PDF + 结论 */
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const gate = path.join(here, 'auto-gate.mjs');
const extra = process.argv.slice(2);
const r = spawnSync(process.execPath, [gate, ...extra, '--export'], {
  stdio: 'inherit',
  cwd: path.join(here, '..'),
  env: { ...process.env, JUYIFANSAN_AUTO_EXPORT: '1' },
});
process.exit(r.status ?? 1);
