/** 首页宫格 / 启动弹窗共用的应用图标（与 `catalog` 的 emoji `icon` 字段区分）。 */
export const APP_GRID_ICON_SOURCES: Record<string, number> = {
  aroma: require('../../assets/icon/aroma-icon.png'),
  game: require('../../assets/icon/game-icon.png'),
  ktv: require('../../assets/icon/ktv-icon.png'),
};

export function appGridIconSource(appId: string): number | undefined {
  return APP_GRID_ICON_SOURCES[appId];
}
