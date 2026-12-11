import { useMemo } from 'react';
import { LinearGradient } from 'expo-linear-gradient';
import { Platform, StyleSheet, Text, TouchableOpacity, View, useWindowDimensions } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { SettingsGearIcon } from './HomeMarketIcons';

function clamp(n: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, n));
}

/** Car / kiosk-friendly chrome sizes from current window (not logical 1920 design pixels). */
export function useHomeChromeMetrics() {
  const { width: w, height: h } = useWindowDimensions();
  return useMemo(() => {
    const shortSide = Math.min(w, h);
    const padH = clamp(Math.round(w * 0.02), 20, 72);
    const padV = clamp(Math.round(h * 0.012), 10, 28);
    const iconMd = clamp(Math.round(shortSide * 0.03), 22, 34);
    const iconSm = clamp(Math.round(iconMd * 0.65), 15, 22);
    const action = clamp(Math.round(shortSide * 0.068), 44, 68);
    const clusterGap = clamp(Math.round(w * 0.028), 28, 88);
    const innerMaxWidth = Math.min(w - padH * 2, 1800);
    const badgeSize = clamp(Math.round(shortSide * 0.018), 22, 32);
    const badgeFont = clamp(Math.round(badgeSize * 0.36), 8, 11);
    const statusFont = clamp(Math.round(shortSide * 0.014), 12, 17);
    const statusGlyph = clamp(Math.round(shortSide * 0.012), 14, 20);
    const statusRowGap = clamp(Math.round(w * 0.012), 12, 24);
    return {
      padH,
      padV,
      iconMd,
      iconSm,
      action,
      clusterGap,
      innerMaxWidth,
      badgeSize,
      badgeFont,
      statusFont,
      statusGlyph,
      statusRowGap,
    };
  }, [w, h]);
}

/** Top vehicle status strip — pinned outside design scale (`Root`); sizes from window. */
export function HomeStatusBar() {
  const m = useHomeChromeMetrics();
  return (
    <View
      style={[
        styles.statusOuter,
        {
          paddingHorizontal: m.padH,
          paddingVertical: m.padV,
          ...Platform.select({
            android: { elevation: 18 },
            default: {},
          }),
        },
      ]}
    >
      <View style={[styles.statusInner, { maxWidth: m.innerMaxWidth, gap: m.statusRowGap }]}>
        <View style={[styles.statusLeft, { gap: m.statusRowGap }]}>
          <View
            style={[
              styles.jdoBadge,
              {
                width: m.badgeSize,
                height: m.badgeSize,
                borderRadius: Math.round(m.badgeSize / 2),
              },
            ]}
          >
            <Text style={[styles.jdoBadgeText, { fontSize: m.badgeFont }]}>JDO</Text>
          </View>
          <Text style={[styles.statusMuted, { fontSize: m.statusFont }]}>560km</Text>
          <Text style={[styles.statusMuted, { fontSize: m.statusFont }]}>D</Text>
        </View>
        <View style={[styles.statusRight, { gap: m.statusRowGap }]}>
          <MoonIcon size={m.statusGlyph} />
          <WifiIcon size={m.statusGlyph} />
          <Text style={[styles.statusMuted, { fontSize: m.statusFont }]}>20°C</Text>
          <BatteryIcon size={m.statusGlyph} />
          <Text style={[styles.statusMuted, { fontSize: m.statusFont }]}>09:20</Text>
        </View>
      </View>
    </View>
  );
}

/**
 * Settings control pinned to the **physical window** (outside `MainDesignHost` scale),
 * so it stays at the display edge on any aspect ratio / letterbox.
 */
export function HomePinnedSettingsButton({
  topOffsetPx,
  onPress,
}: {
  /** Height of pinned status strip — gear sits just below it, flush to window `right`. */
  topOffsetPx: number;
  onPress?: () => void;
}) {
  const m = useHomeChromeMetrics();
  const top = Math.max(0, topOffsetPx) + 8;
  return (
    <TouchableOpacity
      onPress={onPress}
      activeOpacity={0.7}
      accessibilityRole="button"
      accessibilityLabel="设置"
      style={[
        styles.pinnedGearHit,
        {
          top,
          right: m.padH,
        },
      ]}
    >
      <SettingsGearIcon color="#888d9a" />
    </TouchableOpacity>
  );
}

/** Bottom dock — pinned outside design scale (`Root`). */
export function HomeBottomNav() {
  const m = useHomeChromeMetrics();
  return (
    <View
      style={[
        styles.bottomOuter,
        { paddingHorizontal: m.padH, paddingVertical: m.padV },
      ]}
    >
      <View style={[styles.bottomInner, { maxWidth: m.innerMaxWidth }]}>
        <View style={[styles.bottomCluster, { gap: m.clusterGap }]}>
          <NavIcon iconSize={m.iconMd} path="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
          <NavIcon iconSize={m.iconMd} path="M8 7v8a2 2 0 002 2h6M8 7V5a2 2 0 012-2h4.586a1 1 0 01.707.293l4.414 4.414a1 1 0 01.293.707V15a2 2 0 01-2 2h-2M8 7H6a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2v-2" />
          <NavIcon iconSize={m.iconMd} path="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" />
        </View>
        <View style={[styles.tempRow, { gap: m.statusRowGap }]}>
          <NavIcon iconSize={m.iconSm} path="M15 19l-7-7 7-7" />
          <Text style={[styles.tempText, { fontSize: m.statusFont }]}>23°</Text>
          <NavIcon iconSize={m.iconSm} path="M9 5l7 7-7 7" />
        </View>
        <View style={[styles.bottomCluster, { gap: m.clusterGap }]}>
          <GradientAction btnSize={m.action} from="#f472b6" to="#a855f7" path="M13 10V3L4 14h7v7l9-11h-7z" />
          <GradientAction
            btnSize={m.action}
            from="#3b82f6"
            to="#06b6d4"
            path="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3"
          />
          <GradientAction
            btnSize={m.action}
            from="#f59e0b"
            to="#f97316"
            path="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"
          />
          <GradientAction
            btnSize={m.action}
            from="#06b6d4"
            to="#0891b2"
            path="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z"
          />
        </View>
        <View style={[styles.bottomCluster, { gap: m.clusterGap }]}>
          <NavIcon iconSize={m.iconMd} path="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z" />
          <NavIcon iconSize={m.iconMd} path="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3" />
          <NavIcon iconSize={m.iconMd} path="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" />
        </View>
      </View>
    </View>
  );
}

function NavIcon({ path, iconSize }: { path: string; iconSize: number }) {
  const s = iconSize;
  return (
    <Svg pointerEvents="none" width={s} height={s} viewBox="0 0 24 24" fill="none">
      <Path d={path} stroke="#6b7280" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
    </Svg>
  );
}

function GradientAction({
  from,
  to,
  path,
  btnSize,
}: {
  from: string;
  to: string;
  path: string;
  btnSize: number;
}) {
  const iconInner = Math.max(20, Math.round(btnSize * 0.5));
  return (
    <View style={[styles.actionBtn, { width: btnSize, height: btnSize, borderRadius: Math.round(btnSize * 0.25) }]}>
      <LinearGradient
        colors={[from, to]}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
        style={styles.actionGrad}
      >
        <Svg pointerEvents="none" width={iconInner} height={iconInner} viewBox="0 0 24 24" fill="none">
          <Path d={path} stroke="#ffffff" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
        </Svg>
      </LinearGradient>
    </View>
  );
}

function MoonIcon({ size }: { size: number }) {
  return (
    <Svg pointerEvents="none" width={size} height={size} viewBox="0 0 20 20" fill="#9ca3af">
      <Path d="M17.293 13.293A8 8 0 016.707 2.707a8.001 8.001 0 1010.586 10.586z" />
    </Svg>
  );
}

function WifiIcon({ size }: { size: number }) {
  return (
    <Svg pointerEvents="none" width={size} height={size} viewBox="0 0 20 20" fill="#9ca3af">
      <Path
        fillRule="evenodd"
        d="M17.778 8.222c-4.296-4.296-11.26-4.296-15.556 0A1 1 0 01.808 6.808c5.076-5.077 13.308-5.077 18.384 0a1 1 0 01-1.414 1.414zM14.95 11.05a7 7 0 00-9.9 0 1 1 0 01-1.414-1.414 9 9 0 0112.728 0 1 1 0 01-1.414 1.414zM12.12 13.88a3 3 0 00-4.242 0 1 1 0 01-1.415-1.415 5 5 0 017.072 0 1 1 0 01-1.415 1.415zM9 16a1 1 0 011-1h.01a1 1 0 110 2H10a1 1 0 01-1-1z"
        clipRule="evenodd"
      />
    </Svg>
  );
}

function BatteryIcon({ size }: { size: number }) {
  return (
    <Svg pointerEvents="none" width={size} height={size} viewBox="0 0 20 20" fill="#9ca3af">
      <Path d="M8.433 7.418c.155-.103.346-.196.567-.267v1.698a2.305 2.305 0 01-.567-.267C8.07 8.34 8 8.114 8 8c0-.114.07-.34.433-.582zM11 12.849v-1.698c.22.071.412.164.567.267.364.243.433.468.433.582 0 .114-.07.34-.433.582a2.305 2.305 0 01-.567.267z" />
      <Path
        fillRule="evenodd"
        d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-13a1 1 0 10-2 0v.092a4.535 4.535 0 00-1.676.662C6.602 6.234 6 7.009 6 8c0 .99.602 1.765 1.324 2.246.48.32 1.054.545 1.676.662v1.941c-.391-.127-.68-.317-.843-.504a1 1 0 10-1.51 1.31c.562.649 1.413 1.076 2.353 1.253V15a1 1 0 102 0v-.092a4.535 4.535 0 001.676-.662C13.398 13.766 14 12.991 14 12c0-.99-.602-1.765-1.324-2.246A4.535 4.535 0 0011 9.092V7.151c.391.127.68.317.843.504a1 1 0 101.511-1.31c-.563-.649-1.413-1.076-2.354-1.253V5z"
        clipRule="evenodd"
      />
    </Svg>
  );
}

const styles = StyleSheet.create({
  pinnedGearHit: {
    position: 'absolute',
    zIndex: 26,
    padding: 6,
    ...Platform.select({
      android: { elevation: 26 },
      default: {},
    }),
  },
  statusOuter: {
    backgroundColor: 'transparent',
  },
  statusInner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    width: '100%',
    alignSelf: 'center',
  },
  statusLeft: { flexDirection: 'row', alignItems: 'center' },
  statusRight: { flexDirection: 'row', alignItems: 'center' },
  jdoBadge: {
    backgroundColor: '#00d4aa',
    alignItems: 'center',
    justifyContent: 'center',
  },
  jdoBadgeText: { fontWeight: '600', color: '#0f1419' },
  statusMuted: { color: '#9ca3af' },
  bottomOuter: {
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: 'rgba(31,41,55,0.5)',
    backgroundColor: '#0f1419',
    ...Platform.select({
      android: { elevation: 18 },
      default: {},
    }),
  },
  bottomInner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    width: '100%',
    alignSelf: 'center',
  },
  bottomCluster: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  tempRow: { flexDirection: 'row', alignItems: 'center' },
  tempText: { color: '#9ca3af' },
  actionBtn: { overflow: 'hidden' },
  actionGrad: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
