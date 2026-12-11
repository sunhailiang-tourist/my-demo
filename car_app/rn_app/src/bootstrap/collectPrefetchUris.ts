import type { AppInfo } from '../domain/types';

/**
 * 仅收集 catalog 里仍为 `https?://...` 的远程图，供 Splash 预取。
 * 设备图已迁至 `assets/catalog` 时此处为空数组，预取立即通过。
 */
export function collectCatalogImageUris(apps: AppInfo[]): string[] {
  const set = new Set<string>();
  for (const app of apps) {
    const img = app.requiredDevice?.image;
    // Keep a local string variable to help TS narrow reliably across build targets.
    if (typeof img === 'string') {
      const uri = (img as string).trim();
      if (/^https?:\/\//i.test(uri)) set.add(uri);
    }
  }
  return [...set];
}
