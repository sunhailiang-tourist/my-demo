import type { ComponentType } from 'react';
import { useEffect, useMemo, useState } from 'react';
import {
  Image,
  LayoutChangeEvent,
  Platform,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';

import type { AppInfo } from '../domain/types';
import { radius } from '../tokens/radius';
import { HomeBackground } from './home/HomeBackground';
import { HomeBottomNav, HomeStatusBar } from './home/HomeChromeBars';
import {
  CategoryAtmosphereIcon,
  CategoryGameIcon,
  CategoryMusicIcon,
  EmptyDetailIcon,
  HomeAppMarketIcon,
  SettingsGearIcon,
} from './home/HomeMarketIcons';

export type Category = 'music' | 'atmosphere' | 'game';

const categoryMap: Record<string, Category> = {
  ktv: 'music',
  game: 'game',
  aroma: 'atmosphere',
  smartdrive: 'atmosphere',
};

const CATEGORIES: {
  id: Category;
  label: string;
  Icon: ComponentType<{ color?: string }>;
}[] = [
  { id: 'music', label: '音乐律动', Icon: CategoryMusicIcon },
  { id: 'atmosphere', label: '座舱氛围', Icon: CategoryAtmosphereIcon },
  { id: 'game', label: '游戏休闲', Icon: CategoryGameIcon },
];

type Props = {
  apps: AppInfo[];
  purchasedAppIds: Record<string, true>;
  category: string;
  onCategoryChange: (category: string) => void;
  onAppOpen: (app: AppInfo) => void;
};

const MAX_CONTENT = 1400;
const GRID_GAP = 24;

export function HomeScreen({
  apps,
  purchasedAppIds,
  category,
  onCategoryChange,
  onAppOpen,
}: Props) {
  const selectedCategory = category as Category;
  const filteredApps = useMemo(
    () => apps.filter((a) => categoryMap[a.id] === selectedCategory),
    [apps, selectedCategory],
  );
  const [selectedApp, setSelectedApp] = useState<AppInfo | null>(
    filteredApps[0] ?? null,
  );
  const [gridWidth, setGridWidth] = useState(0);

  useEffect(() => {
    if (selectedApp && categoryMap[selectedApp.id] === selectedCategory) return;
    setSelectedApp(filteredApps[0] ?? null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedCategory, filteredApps]);

  const isPurchased = selectedApp ? !!purchasedAppIds[selectedApp.id] : false;

  const onGridLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    if (w > 0 && w !== gridWidth) setGridWidth(w);
  };

  const tileWidth =
    gridWidth > 0 ? Math.max(0, Math.floor((gridWidth - GRID_GAP) / 2)) : undefined;

  const placeholders = Math.max(0, 4 - filteredApps.length);

  return (
    <View style={styles.root}>
      <HomeBackground />
      <HomeStatusBar />

      <View style={styles.mainColumn}>
        <View style={styles.titleRow}>
          <Text style={styles.headerTitle}>JDO BYOD 应用</Text>
          <TouchableOpacity style={styles.settingsBtn} activeOpacity={0.7}>
            <SettingsGearIcon />
          </TouchableOpacity>
        </View>

        <View style={styles.centerBand}>
          <View style={styles.maxRow}>
            <View style={styles.leftCol}>
              <View style={styles.categoryRow}>
                {CATEGORIES.map((c) => {
                  const selected = selectedCategory === c.id;
                  const iconColor = selected ? '#11131a' : '#9ca3af';
                  return (
                    <TouchableOpacity
                      key={c.id}
                      onPress={() => onCategoryChange(c.id)}
                      activeOpacity={0.85}
                      style={[
                        styles.pill,
                        selected ? styles.pillSelected : styles.pillUnselected,
                      ]}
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

              <View style={styles.gridMeasure} onLayout={onGridLayout}>
                <View style={styles.grid}>
                  {filteredApps.map((app) => {
                    const selected = selectedApp?.id === app.id;
                    const wStyle = tileWidth != null ? { width: tileWidth } : styles.tileFlex;
                    return (
                      <TouchableOpacity
                        key={app.id}
                        onPress={() => setSelectedApp(app)}
                        activeOpacity={0.9}
                        style={[styles.tileOuter, wStyle, selected ? styles.tileOuterSelected : null]}
                      >
                        <LinearGradient
                          colors={['#4a505f', '#2c303c']}
                          start={{ x: 0.5, y: 0 }}
                          end={{ x: 0.5, y: 1 }}
                          style={styles.tileGradient}
                        >
                          <View style={styles.tileInner}>
                            <View style={styles.iconSlot}>
                              <HomeAppMarketIcon appId={app.id} size={80} />
                            </View>
                            <Text style={styles.appName}>{app.name}</Text>
                          </View>
                        </LinearGradient>
                      </TouchableOpacity>
                    );
                  })}
                  {Array.from({ length: placeholders }).map((_, i) => {
                    const wStyle = tileWidth != null ? { width: tileWidth } : styles.tileFlex;
                    return (
                      <View key={`ph-${i}`} style={[styles.placeholderOuter, wStyle]}>
                        <LinearGradient
                          colors={['#3a3f4e', '#252834']}
                          start={{ x: 0.5, y: 0 }}
                          end={{ x: 0.5, y: 1 }}
                          style={styles.placeholderGradient}
                        >
                          <View style={styles.placeholderInner}>
                            <Text style={styles.phLine1}>更多设备</Text>
                            <Text style={styles.phLine2}>敬请期待</Text>
                          </View>
                        </LinearGradient>
                      </View>
                    );
                  })}
                </View>
              </View>
            </View>

            <View style={styles.rightCol}>
              <View style={styles.rightSpacer} />
              {selectedApp ? (
                <View style={styles.detailCard}>
                  <View style={styles.detailImageWrap}>
                    <Image
                      source={{ uri: selectedApp.requiredDevice.image }}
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

      <HomeBottomNav />
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: '#11131a',
    overflow: 'hidden',
  },
  mainColumn: {
    flex: 1,
    zIndex: 10,
    overflow: 'hidden',
  },
  titleRow: {
    width: '100%',
    alignItems: 'center',
    justifyContent: 'center',
    paddingTop: 24,
    paddingBottom: 8,
  },
  headerTitle: {
    color: '#e2e4e9',
    fontSize: 20,
    fontWeight: '500',
    letterSpacing: 0.8,
  },
  settingsBtn: {
    position: 'absolute',
    right: 48,
    top: 24,
    padding: 4,
  },
  centerBand: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingBottom: 48,
    paddingHorizontal: 48,
    minHeight: 0,
  },
  maxRow: {
    width: '100%',
    maxWidth: MAX_CONTENT,
    flexDirection: 'row',
    gap: 40,
    alignItems: 'flex-start',
    minHeight: 0,
  },
  leftCol: {
    width: '45%',
    flexDirection: 'column',
    gap: 32,
    minHeight: 0,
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
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 4,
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
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: GRID_GAP,
  },
  tileFlex: {
    flexGrow: 1,
    flexBasis: '47%',
    minWidth: 0,
    maxWidth: '48%',
  },
  tileOuter: {
    height: 240,
    borderRadius: 20,
    overflow: 'hidden',
    opacity: 0.9,
    borderTopWidth: 1,
    borderTopColor: '#5a6275',
  },
  tileOuterSelected: {
    opacity: 1,
    borderTopWidth: 0,
    borderWidth: 1,
    borderColor: '#7a8398',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 10 },
    shadowOpacity: 0.25,
    shadowRadius: 16,
    elevation: 8,
  },
  tileGradient: {
    flex: 1,
  },
  tileInner: {
    flex: 1,
    padding: 24,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 24,
  },
  iconSlot: {
    height: 128,
    width: '100%',
    alignItems: 'center',
    justifyContent: 'center',
  },
  appName: {
    color: '#d1d5db',
    fontSize: 17,
    fontWeight: '500',
    letterSpacing: 0.5,
  },
  placeholderOuter: {
    height: 240,
    borderRadius: 20,
    overflow: 'hidden',
    borderTopWidth: 1,
    borderTopColor: '#4a5060',
  },
  placeholderGradient: { flex: 1 },
  placeholderInner: {
    flex: 1,
    padding: 24,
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
  },
  rightSpacer: {
    height: 44,
    marginBottom: 32,
  },
  detailCard: {
    width: '100%',
    height: 504,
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
      android: { elevation: 12 },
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
    borderTopWidth: 1,
    borderTopColor: '#6b7286',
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
