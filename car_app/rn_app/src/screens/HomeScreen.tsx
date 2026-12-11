import type { ComponentType } from 'react';
import { useEffect, useMemo, useState } from 'react';
import {
  Image,
  LayoutChangeEvent,
  Platform,
  StyleSheet,
  Text,
  TouchableOpacity,
  useWindowDimensions,
  View,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';

import { APP_GRID_ICON_SOURCES } from '../domain/appGridIcons';
import { homeAppCategoryForAppId, type HomeAppCategory } from '../domain/homeAppCategory';
import type { AppInfo } from '../domain/types';
import { computeCoverCropInsetsDesign } from '../layout/designScale';
import { useStageScale } from '../layout/StageScaleContext';
import { useHomeShellInsets } from './home/HomeShellInsetContext';
import { radius } from '../tokens/radius';
import { deviceImageSource } from '../utils/deviceImageSource';
import { HomeBackground } from './home/HomeBackground';
import {
  CategoryAtmosphereIcon,
  CategoryGameIcon,
  CategoryMusicIcon,
  EmptyDetailIcon,
} from './home/HomeMarketIcons';

const CATEGORIES: {
  id: HomeAppCategory;
  label: string;
  Icon: ComponentType<{ color?: string }>;
}[] = [
  { id: 'music', label: '音乐律动', Icon: CategoryMusicIcon },
  { id: 'atmosphere', label: '座舱氛围', Icon: CategoryAtmosphereIcon },
  { id: 'game', label: '休闲游戏', Icon: CategoryGameIcon },
];

type Props = {
  apps: AppInfo[];
  purchasedAppIds: Record<string, true>;
  category: string;
  /** 从支付成功 / 订单详情等回首页时由 flow 注入，同步左侧选中应用后由 `onHomeFocusConsumed` 清空。 */
  focusAppId: string | null;
  onHomeFocusConsumed: () => void;
  onCategoryChange: (category: string) => void;
  onAppOpen: (app: AppInfo) => void;
};

const MAX_CONTENT = 1400;
const GRID_GAP = 24;

/** Main block layout width −8% (before uniform `REGION_SCALE`). */
const MAIN_BLOCK_WIDTH = Math.round(MAX_CONTENT * 0.92);

/** Step 1: main block height −10% (tiles, row gap, column spacers). */
const HEIGHT_SHRINK = 0.9;
/** Step 2: entire main block uniform −10%. */
const REGION_SCALE_STEP = 0.9;
/** Extra −5% on W and H (same aspect); `scale` anchor keeps block centered + `translateY` unchanged. */
const REGION_SCALE_FINE = 0.95;
const REGION_SCALE = REGION_SCALE_STEP * REGION_SCALE_FINE;
/** Shift main block up by this fraction of `centerBand` height (measured onLayout). */
const MAIN_BLOCK_SHIFT_UP_RATIO = 0.1;

const BASE_TILE = 210;
const TILE_HEIGHT = Math.round(BASE_TILE * HEIGHT_SHRINK);
const GRID_COL_GAP = GRID_GAP;
const GRID_ROW_GAP = Math.round(GRID_GAP * HEIGHT_SHRINK);
const DETAIL_CARD_HEIGHT = TILE_HEIGHT * 2 + GRID_ROW_GAP;
/** Slightly taller than legacy ratio so grid PNGs stay inside the icon slot. */
const ICON_SLOT_HEIGHT = Math.round((140 * TILE_HEIGHT) / 240);
const MARKET_ICON_SIZE = Math.round((80 * TILE_HEIGHT) / 240);
/** Keep icon + label within fixed `TILE_HEIGHT` — excess clips on Android (`overflow: hidden`). */
const TILE_INNER_PADDING = 12;
const TILE_INNER_GAP = 10;
const LEFT_COL_GAP = Math.round(32 * HEIGHT_SHRINK);
const RIGHT_SPACER_H = Math.round(44 * HEIGHT_SHRINK);
const RIGHT_SPACER_MB = Math.round(32 * HEIGHT_SHRINK);

/** 网格图标与文案完全写死，不与选中态/按压态联动。 */
const GRID_TILE_STATIC: Record<string, { source: number; label: string }> = {
  aroma: { source: APP_GRID_ICON_SOURCES.aroma, label: '车载香薰' },
  game: { source: APP_GRID_ICON_SOURCES.game, label: 'Switch投屏' },
  ktv: { source: APP_GRID_ICON_SOURCES.ktv, label: '卡拉OK' },
};

export function HomeScreen({
  apps,
  purchasedAppIds,
  category,
  focusAppId,
  onHomeFocusConsumed,
  onCategoryChange,
  onAppOpen,
}: Props) {
  const { width: winW, height: winH } = useWindowDimensions();
  const { scale: stageScale } = useStageScale();
  const { bottomPx: shellBottomPx } = useHomeShellInsets();
  const bottomInsetLogical =
    shellBottomPx > 0 && stageScale > 0 ? Math.ceil(shellBottomPx / stageScale) : 0;
  const hasBottomDock = shellBottomPx > 0;
  const relaxedPads = stageScale > 1;
  const coverCrop = useMemo(
    () => computeCoverCropInsetsDesign(winW, winH, stageScale),
    [winW, winH, stageScale],
  );
  /** 与订单详情顶栏对齐：下移标题，并补偿 cover 裁切。 */
  const titleRowPad = useMemo(
    () => ({
      paddingTop: Math.round(52 + coverCrop.top + 16),
      paddingBottom: relaxedPads ? 6 : 8,
    }),
    [coverCrop.top, relaxedPads],
  );
  const selectedCategory = category as HomeAppCategory;
  const filteredApps = useMemo(
    () => apps.filter((a) => homeAppCategoryForAppId(a.id) === selectedCategory),
    [apps, selectedCategory],
  );
  const [selectedApp, setSelectedApp] = useState<AppInfo | null>(
    filteredApps[0] ?? null,
  );
  const [centerBandHeight, setCenterBandHeight] = useState(0);
  /** Explicit tile widths — Android sometimes gives the 2nd `flex:1` cell zero drawable area. */
  const [gridInnerW, setGridInnerW] = useState(0);

  useEffect(() => {
    if (focusAppId) return;
    if (selectedApp && homeAppCategoryForAppId(selectedApp.id) === selectedCategory) return;
    setSelectedApp(filteredApps[0] ?? null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focusAppId, selectedCategory, filteredApps]);

  useEffect(() => {
    if (!focusAppId) return;
    const app = apps.find((a) => a.id === focusAppId);
    if (app) setSelectedApp(app);
    onHomeFocusConsumed();
  }, [focusAppId, apps, onHomeFocusConsumed]);

  const isPurchased = selectedApp ? !!purchasedAppIds[selectedApp.id] : false;

  const placeholders = Math.max(0, 4 - filteredApps.length);

  const gridCells = useMemo(
    () => [
      ...filteredApps.map((app) => ({ kind: 'app' as const, app })),
      ...Array.from({ length: placeholders }, (_, i) => ({ kind: 'ph' as const, i })),
    ],
    [filteredApps, placeholders],
  );

  const shiftUpPx =
    centerBandHeight > 0 ? Math.round(centerBandHeight * MAIN_BLOCK_SHIFT_UP_RATIO) : 0;

  // On scaled-up stages (e.g. 2560×1600 → ~1.333), reduce legacy "shrink tuning"
  // so the main block doesn't look overly small against the larger canvas.
  const shrinkRelax = stageScale > 1 ? Math.min(1, (stageScale - 1) / 0.333) : 0;
  const regionScaleEffective = REGION_SCALE + (1 - REGION_SCALE) * shrinkRelax;
  // The baseline design had a slight "shift up" to compensate for bottom dock weight.
  // On larger stages this reads as overall drift; fade it out as we relax shrink.
  const shiftUpPxEffective = Math.round(shiftUpPx * (1 - shrinkRelax));

  const onCenterBandLayout = (e: LayoutChangeEvent) => {
    const h = e.nativeEvent.layout.height;
    if (h > 0 && h !== centerBandHeight) setCenterBandHeight(h);
  };

  const onGridMeasure = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    if (w > 0 && w !== gridInnerW) setGridInnerW(w);
  };

  const tilePixelW =
    gridInnerW > 0 ? Math.max(0, Math.floor((gridInnerW - GRID_COL_GAP) / 2)) : null;

  const gridIconPx = Math.max(32, Math.round(MARKET_ICON_SIZE * 1.3));

  return (
    <View
      style={[
        styles.root,
        bottomInsetLogical > 0 ? { paddingBottom: bottomInsetLogical } : null,
      ]}
    >
      <HomeBackground />
      <View style={styles.mainColumn}>
        <View style={[styles.titleRow, titleRowPad]}>
          <Text style={styles.headerTitle}>JDO BYOD 应用</Text>
        </View>

        <View
          style={[
            styles.centerBand,
            hasBottomDock
              ? { paddingTop: 12, paddingBottom: 14, paddingHorizontal: 48 }
              : relaxedPads
                ? { paddingTop: 24, paddingBottom: 24 }
                : null,
          ]}
          onLayout={onCenterBandLayout}
        >
          <View
            style={[
              styles.mainRegionOuter,
              shiftUpPxEffective > 0 ? { transform: [{ translateY: -shiftUpPxEffective }] } : null,
            ]}
          >
            <View
              style={[styles.mainRegionInner, { transform: [{ scale: regionScaleEffective }] }]}
              collapsable={false}
            >
              <View style={styles.mainStage}>
                <View style={styles.maxRow}>
                  <View style={styles.leftCol}>
                    <View style={styles.categoryRow}>
                {CATEGORIES.map((c) => {
                  const selected = selectedCategory === c.id;
                  const iconColor = selected ? '#11131a' : '#9ca3af';
                  return (
                    <TouchableOpacity
                      key={c.id}
                      activeOpacity={0.7}
                      onPress={() => onCategoryChange(c.id)}
                      style={[styles.pill, selected ? styles.pillSelected : styles.pillUnselected]}
                    >
                      <c.Icon color={iconColor} />
                      <Text
                        style={[
                          styles.pillText,
                          selected ? styles.pillTextSelected : styles.pillTextUnselected,
                        ]}
                      >
                        {c.label}
                      </Text>
                    </TouchableOpacity>
                  );
                    })}
                    </View>

                    <View style={styles.gridMeasure} onLayout={onGridMeasure}>
                      {[0, 1].map((rowIdx) => (
                        <View
                          key={`grid-row-${rowIdx}`}
                          style={rowIdx === 0 ? styles.gridRow : [styles.gridRow, styles.gridRowGap]}
                        >
                          {[0, 1].map((colIdx) => {
                            const i = rowIdx * 2 + colIdx;
                            const cell = gridCells[i];
                            const gapAfter =
                              colIdx === 0 ? { marginRight: GRID_COL_GAP } : null;
                            const cellW =
                              tilePixelW != null
                                ? { width: tilePixelW }
                                : styles.gridCellFlex;
                            if (!cell) {
                              return (
                                <View
                                  key={`empty-${rowIdx}-${colIdx}`}
                                  style={[styles.gridCellHit, cellW, gapAfter]}
                                />
                              );
                            }
                            if (cell.kind === 'ph') {
                              return (
                                <LinearGradient
                                  key={`ph-${cell.i}-r${rowIdx}c${colIdx}`}
                                  colors={['#3a3f4e', '#252834']}
                                  start={{ x: 0.5, y: 0 }}
                                  end={{ x: 0.5, y: 1 }}
                                  style={[
                                    styles.placeholderFill,
                                    styles.gridCellHit,
                                    cellW,
                                    gapAfter,
                                  ]}
                                >
                                  <View style={styles.placeholderInner}>
                                    <Text style={styles.phLine1}>更多设备</Text>
                                    <Text style={styles.phLine2}>敬请期待</Text>
                                  </View>
                                </LinearGradient>
                              );
                            }
                            const { app } = cell;
                            const selected = selectedApp?.id === app.id;
                            const face = GRID_TILE_STATIC[app.id];
                            return (
                              <TouchableOpacity
                                key={`${app.id}-r${rowIdx}c${colIdx}`}
                                activeOpacity={0.92}
                                onPress={() => setSelectedApp(app)}
                                style={[
                                  styles.tileHit,
                                  styles.gridCellHit,
                                  cellW,
                                  gapAfter,
                                  selected ? styles.tileHitSelected : null,
                                ]}
                              >
                                <View
                                  style={[
                                    styles.tileFace,
                                    selected ? null : styles.tileFaceDim,
                                    {
                                      backgroundColor: selected ? '#2c303c' : '#252934',
                                    },
                                  ]}
                                  collapsable={false}
                                >
                                  {face ? (
                                    <View style={styles.iconSlot} collapsable={false}>
                                      <Image
                                        source={face.source}
                                        style={{ width: gridIconPx, height: gridIconPx }}
                                        resizeMode="contain"
                                      />
                                    </View>
                                  ) : (
                                    <View style={styles.iconSlot} collapsable={false} />
                                  )}
                                  <Text
                                    style={[styles.appName, selected ? null : styles.appNameMuted]}
                                  >
                                    {face?.label ?? app.name}
                                  </Text>
                                </View>
                              </TouchableOpacity>
                            );
                          })}
                        </View>
                      ))}
                    </View>
                  </View>

                  <View style={styles.rightCol}>
                    <View style={styles.rightSpacer} />
                    {selectedApp ? (
                      <View style={styles.detailCard}>
                        <View style={styles.detailImageWrap}>
                          <Image
                            source={deviceImageSource(selectedApp.requiredDevice.image)}
                            style={styles.detailImage}
                            resizeMode="cover"
                          />
                        </View>
                        <View style={styles.detailBody}>
                          <View style={styles.detailTextCol}>
                            <Text style={styles.detailTitle}>{selectedApp.name}</Text>
                            <Text style={styles.detailDesc} numberOfLines={2}>
                              {selectedApp.description}
                            </Text>
                          </View>
                          <View style={styles.detailCTA}>
                            <View style={styles.priceSlot}>
                              {!isPurchased ? (
                                <Text style={styles.price}>
                                  ¥ {selectedApp.requiredDevice.price}
                                </Text>
                              ) : null}
                            </View>
                            <TouchableOpacity
                              activeOpacity={0.92}
                              onPress={() => onAppOpen(selectedApp)}
                              style={styles.primaryBtnWrap}
                            >
                              <LinearGradient
                                colors={['#5c6374', '#404654']}
                                start={{ x: 0.5, y: 0 }}
                                end={{ x: 0.5, y: 1 }}
                                style={styles.primaryGradient}
                              >
                                <Text style={styles.primaryButtonText}>
                                  {isPurchased ? '打开' : '去购买'}
                                </Text>
                              </LinearGradient>
                            </TouchableOpacity>
                          </View>
                        </View>
                      </View>
                    ) : (
                      <View style={[styles.detailCard, styles.detailCardEmpty]}>
                        <EmptyDetailIcon />
                        <Text style={styles.emptyText}>选择左侧应用查看详情</Text>
                      </View>
                    )}
                  </View>
                </View>
              </View>
            </View>
          </View>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    flexDirection: 'column',
    backgroundColor: '#11131a',
    overflow: 'hidden',
  },
  mainColumn: {
    flex: 1,
    minHeight: 0,
    zIndex: 10,
    overflow: 'hidden',
    flexDirection: 'column',
  },
  /** Web: `shrink-0` + `pt-6 pb-2`. */
  titleRow: {
    width: '100%',
    flexShrink: 0,
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerTitle: {
    color: '#e2e4e9',
    fontSize: 20,
    fontWeight: '500',
    letterSpacing: 0.8,
  },
  /**
   * Web: `flex-1 flex items-center justify-center pb-12 px-12` inside column that extends to
   * viewport bottom (bottom nav is `fixed`, so it does not shorten this region).
   * Symmetric vertical padding helps the whole main block read as centered vs. the dock.
   */
  centerBand: {
    flex: 1,
    minHeight: 0,
    alignItems: 'center',
    justifyContent: 'center',
    paddingTop: 48,
    paddingBottom: 48,
    paddingHorizontal: 48,
  },
  /** Centers scaled block horizontally inside `centerBand`. */
  mainRegionOuter: {
    width: '100%',
    alignItems: 'center',
    justifyContent: 'center',
    flexShrink: 0,
  },
  /** Logical width `MAIN_BLOCK_WIDTH` (−8% vs 1400), then `REGION_SCALE` (includes extra −5%) on transform. */
  mainRegionInner: {
    width: MAIN_BLOCK_WIDTH,
    maxWidth: '100%',
    flexShrink: 0,
  },
  mainStage: {
    width: '100%',
    flexShrink: 0,
    alignItems: 'center',
  },
  maxRow: {
    width: '100%',
    flexDirection: 'row',
    gap: 40,
    alignItems: 'flex-start',
    flexShrink: 0,
  },
  leftCol: {
    width: '45%',
    flexDirection: 'column',
    gap: LEFT_COL_GAP,
    flexShrink: 0,
    /** Draw above `rightCol` so详情区不可能盖住第二列网格（Android 叠层顺序）。 */
    zIndex: 50,
    ...Platform.select({
      android: { elevation: 28 },
      default: {},
    }),
  },
  categoryRow: {
    flexDirection: 'row',
    gap: 16,
    paddingLeft: 4,
  },
  pill: {
    height: 44,
    paddingHorizontal: 20,
    borderRadius: 999,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  pillSelected: {
    backgroundColor: '#e2e4e9',
    ...Platform.select({
      ios: {
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 4 },
        shadowOpacity: 0.25,
        shadowRadius: 6,
      },
      android: { elevation: 0 },
      default: {
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 4 },
        shadowOpacity: 0.25,
        shadowRadius: 6,
        elevation: 4,
      },
    }),
  },
  pillUnselected: {
    backgroundColor: 'rgba(41,44,54,0.8)',
    borderWidth: 1,
    borderColor: 'rgba(60,65,80,0.3)',
  },
  pillText: {
    fontSize: 15,
    fontWeight: '500',
  },
  pillTextSelected: {
    color: '#11131a',
  },
  pillTextUnselected: {
    color: '#9ca3af',
  },
  gridMeasure: {
    minHeight: 0,
    width: '100%',
  },
  /** Two rows × two cells — same layout as before, friendlier to Android row flex. */
  gridRow: {
    flexDirection: 'row',
    alignItems: 'stretch',
    width: '100%',
  },
  gridRowGap: {
    marginTop: GRID_ROW_GAP,
  },
  /** Fallback before `onLayout` — same width intent as explicit `tilePixelW`. */
  gridCellFlex: {
    flex: 1,
    minWidth: 0,
  },
  gridCellHit: {
    minWidth: 0,
  },
  /**
   * Android: `borderRadius` + `overflow: 'hidden'` on the same host as flex children
   * often makes the **second column** subtree not draw (known RN / HW compositor quirk).
   * Keep `overflow: 'visible'` on Android; rounding is still from `borderRadius` + inner `tileFace`.
   */
  tileHit: {
    height: TILE_HEIGHT,
    borderRadius: 20,
    ...Platform.select({
      android: { overflow: 'visible' },
      default: { overflow: 'hidden' },
    }),
    // Keep border widths constant to avoid "jump" on press/selection.
    borderWidth: 1,
    borderColor: 'transparent',
    borderTopColor: '#5a6275',
    backgroundColor: '#2c303c',
  },
  /** 当前选中：仅描边（无阴影 / elevation，避免再叠一层合成问题）。 */
  tileHitSelected: {
    borderColor: '#7a8398',
    borderTopColor: '#7a8398',
  },
  /** 未选中：整块略压暗（opacity 在 `tileFace` 上，不在 TouchableOpacity 上，减少 Android 点击异常）。 */
  tileFaceDim: {
    opacity: 0.88,
  },
  tileFace: {
    width: '100%',
    height: '100%',
    borderRadius: 20,
    padding: TILE_INNER_PADDING,
    alignItems: 'center',
    justifyContent: 'center',
  },
  iconSlot: {
    height: ICON_SLOT_HEIGHT,
    width: '100%',
    maxHeight: ICON_SLOT_HEIGHT,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: TILE_INNER_GAP,
  },
  appName: {
    color: '#d1d5db',
    fontSize: 17,
    fontWeight: '500',
    letterSpacing: 0.5,
  },
  appNameMuted: {
    color: '#9ca3af',
  },
  /**
   * 「更多设备」占位：单层渐变 + 圆角裁剪，避免外层 `View` 圆角底 + 内层渐变在 Android
   * `overflow: visible` 时露出双层圆角边缘。
   */
  placeholderFill: {
    height: TILE_HEIGHT,
    minWidth: 0,
    borderRadius: 20,
    overflow: 'hidden',
  },
  placeholderInner: {
    flex: 1,
    padding: TILE_INNER_PADDING,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  phLine1: {
    color: '#9ca3af',
    fontSize: 15,
    textAlign: 'center',
  },
  phLine2: {
    color: '#9ca3af',
    fontSize: 15,
    textAlign: 'center',
  },
  rightCol: {
    flex: 1,
    flexDirection: 'column',
    minWidth: 0,
    zIndex: 0,
    /** 防止子视图在部分机型上向左「挤出」绘制区盖住左侧第二格。 */
    overflow: 'hidden',
  },
  rightSpacer: {
    height: RIGHT_SPACER_H,
    marginBottom: RIGHT_SPACER_MB,
  },
  detailCard: {
    width: '100%',
    height: DETAIL_CARD_HEIGHT,
    borderRadius: radius.xl,
    backgroundColor: '#292d38',
    borderWidth: 1,
    borderColor: '#3b4050',
    overflow: 'hidden',
    ...Platform.select({
      ios: {
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 12 },
        shadowOpacity: 0.2,
        shadowRadius: 24,
      },
      android: { elevation: 0 },
    }),
  },
  detailCardEmpty: {
    alignItems: 'center',
    justifyContent: 'center',
    gap: 16,
  },
  emptyText: {
    color: '#6b7280',
    fontSize: 14,
  },
  detailImageWrap: {
    height: '65%',
    paddingHorizontal: 12,
    paddingTop: 12,
    paddingBottom: 0,
    overflow: 'hidden',
  },
  detailImage: {
    width: '100%',
    height: '100%',
    borderTopLeftRadius: radius.md,
    borderTopRightRadius: radius.md,
    borderBottomLeftRadius: 0,
    borderBottomRightRadius: 0,
  },
  detailBody: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: 24,
    paddingHorizontal: 32,
    paddingVertical: 32,
  },
  detailTextCol: {
    flex: 1,
    justifyContent: 'flex-start',
  },
  detailTitle: {
    color: '#ffffff',
    fontSize: 24,
    fontWeight: '500',
    marginBottom: 12,
  },
  detailDesc: {
    color: '#8e95a5',
    fontSize: 16,
    lineHeight: 24,
    paddingRight: 16,
  },
  detailCTA: {
    width: 160,
    alignItems: 'center',
    justifyContent: 'center',
    alignSelf: 'center',
    gap: 4,
  },
  priceSlot: {
    height: 28,
    marginBottom: 4,
    alignItems: 'center',
    justifyContent: 'center',
  },
  price: {
    color: '#e2e4e9',
    fontSize: 15,
    fontWeight: '500',
    letterSpacing: 1.2,
  },
  primaryBtnWrap: {
    width: '100%',
    borderRadius: radius.md,
    overflow: 'hidden',
  },
  primaryGradient: {
    paddingVertical: 14,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryButtonText: {
    color: '#e2e4e9',
    fontSize: 17,
    fontWeight: '500',
  },
});
