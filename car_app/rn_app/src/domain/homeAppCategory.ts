/** Home 顶部分类 pill 与 catalog `app.id` 的对应（单一事实源）。 */
export type HomeAppCategory = 'music' | 'atmosphere' | 'game';

const APP_TO_HOME_CATEGORY: Record<string, HomeAppCategory> = {
  ktv: 'music',
  game: 'game',
  aroma: 'atmosphere',
};

export function homeAppCategoryForAppId(appId: string): HomeAppCategory {
  return APP_TO_HOME_CATEGORY[appId] ?? 'atmosphere';
}
