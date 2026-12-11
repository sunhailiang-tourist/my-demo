export const DESIGN_WIDTH = 1920;
export const DESIGN_HEIGHT = 1080;

/** `contain`: letterbox / pillarbox, full 1920×1080 canvas visible (legacy scheme 1). */
/** `cover`: fills the window on one axis, may crop on the other (CSS `background-size: cover`). */
/** `auto` (default): `contain` on small windows; on large displays where the window is *taller* than the 16:9 design slab (e.g. 16:10 kiosks), use `cover` so vertical gutters disappear. */
export type DesignScaleMode = 'contain' | 'cover' | 'auto';

function modeFromEnv(): DesignScaleMode {
  const raw = (process.env.EXPO_PUBLIC_DESIGN_SCALE_MODE ?? 'auto').trim().toLowerCase();
  if (raw === 'contain' || raw === 'min') return 'contain';
  if (raw === 'cover' || raw === 'max') return 'cover';
  return 'auto';
}

/**
 * Computes uniform scale factor for mapping the 1920×1080 logical design into `windowWidth×windowHeight`.
 */
export function computeDesignScale(
  windowWidth: number,
  windowHeight: number,
  mode?: DesignScaleMode,
): number {
  if (windowWidth <= 0 || windowHeight <= 0) return 1;
  const sx = windowWidth / DESIGN_WIDTH;
  const sy = windowHeight / DESIGN_HEIGHT;
  const resolved = mode ?? modeFromEnv();

  if (resolved === 'contain') {
    return Math.min(sx, sy);
  }
  if (resolved === 'cover') {
    return Math.max(sx, sy);
  }

  // auto
  const designAR = DESIGN_WIDTH / DESIGN_HEIGHT;
  const winAR = windowWidth / windowHeight;
  // Phones / small layouts: classic contain (fit entire canvas).
  if (!(sx >= 1 && sy >= 1)) {
    return Math.min(sx, sy);
  }
  // Large landscape slab taller than our 16:9 design ⇒ extra vertical gutters with `contain`.
  // Prefer vertical fill / crop sides (automotive panels are usually centrally composed).
  if (winAR < designAR - 1e-6) {
    return Math.max(sx, sy);
  }
  return Math.min(sx, sy);
}

/**
 * When `cover` crops the scaled 1920×1080 canvas, returns how many **design-space** px
 * are clipped on each edge (use as extra padding so chrome stays inside the safe area).
 */
export function computeCoverCropInsetsDesign(
  windowWidth: number,
  windowHeight: number,
  scale?: number,
): { left: number; right: number; top: number; bottom: number } {
  if (windowWidth <= 0 || windowHeight <= 0) {
    return { left: 0, right: 0, top: 0, bottom: 0 };
  }
  const s = scale ?? computeDesignScale(windowWidth, windowHeight);
  const scaledW = DESIGN_WIDTH * s;
  const scaledH = DESIGN_HEIGHT * s;
  const left = Math.max(0, (scaledW - windowWidth) / 2 / s);
  const right = left;
  const top = Math.max(0, (scaledH - windowHeight) / 2 / s);
  const bottom = top;
  return { left, right, top, bottom };
}

export function resolveDesignScaleMode(
  windowWidth: number,
  windowHeight: number,
): DesignScaleMode {
  if (windowWidth <= 0 || windowHeight <= 0) return 'contain';
  const sx = windowWidth / DESIGN_WIDTH;
  const sy = windowHeight / DESIGN_HEIGHT;
  const resolved = modeFromEnv();
  if (resolved !== 'auto') return resolved;

  const designAR = DESIGN_WIDTH / DESIGN_HEIGHT;
  const winAR = windowWidth / windowHeight;
  if (!(sx >= 1 && sy >= 1)) return 'contain';
  return winAR < designAR - 1e-6 ? 'cover' : 'contain';
}
