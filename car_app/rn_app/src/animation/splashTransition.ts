/** 原生 #11131a → JS loading 淡入（掩盖 hideAsync 瞬时切换） */
export const SPLASH_ENTER_MS = 420;

/** loading ↔ 首页交叉淡入淡出，与 Web `motion` exit 0.8s 对齐 */
export const SPLASH_EXIT_MS = 800;

export const SPLASH_ENTER_EASING = 'easeOutCubic' as const;
export const SPLASH_EXIT_EASING = 'easeInOutCubic' as const;
