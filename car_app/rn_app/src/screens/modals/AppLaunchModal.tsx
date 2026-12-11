import { useEffect, useMemo, useRef } from 'react';
import { Animated, Easing, Image, Platform, StyleSheet, Text, View } from 'react-native';

import { appGridIconSource } from '../../domain/appGridIcons';
import type { AppInfo } from '../../domain/types';
import { colors } from '../../tokens/colors';
import { radius } from '../../tokens/radius';

type Props = {
  app: AppInfo;
  onComplete: () => void;
};

const ICON_BOX_BASE = 128;
/** 启动弹窗中间图标方格相对原尺寸放大 15%。 */
const ICON_BOX_SCALE = 1.15;
const ICON_BOX_SIZE = Math.round(ICON_BOX_BASE * ICON_BOX_SCALE);
/** 图标在方格内留白，保证视觉居中。 */
const ICON_IMAGE_SIZE = Math.round(ICON_BOX_SIZE * 0.78);

const DOT_DIM = 0.3;
const DOT_PULSE_MS = 420;
const DOT_STAGGER_MS = 180;
const NAME_FONT = 22;
/** 与应用名共用行高，保证三点与文字底对齐。 */
const NAME_LINE_HEIGHT = 30;
/** 实心点字号（略大于应用名，与文字底对齐）。 */
const DOT_FONT = 16;

/** 三点错峰明暗循环，形成光感流动 loading。 */
function useLaunchDotOpacities() {
  const opacities = useRef([
    new Animated.Value(DOT_DIM),
    new Animated.Value(DOT_DIM),
    new Animated.Value(DOT_DIM),
  ]).current;

  useEffect(() => {
    const loops = opacities.map((opacity, index) => {
      const loop = Animated.loop(
        Animated.sequence([
          Animated.delay(index * DOT_STAGGER_MS),
          Animated.timing(opacity, {
            toValue: 1,
            duration: DOT_PULSE_MS,
            easing: Easing.inOut(Easing.ease),
            useNativeDriver: true,
          }),
          Animated.timing(opacity, {
            toValue: DOT_DIM,
            duration: DOT_PULSE_MS,
            easing: Easing.inOut(Easing.ease),
            useNativeDriver: true,
          }),
        ]),
      );
      loop.start();
      return loop;
    });
    return () => loops.forEach((l) => l.stop());
  }, [opacities]);

  return opacities;
}

export function AppLaunchModal({ app, onComplete }: Props) {
  const opacity = useRef(new Animated.Value(0)).current;
  const scale = useRef(new Animated.Value(0.96)).current;
  const iconSource = useMemo(() => appGridIconSource(app.id), [app.id]);
  const dotOpacities = useLaunchDotOpacities();

  useEffect(() => {
    Animated.parallel([
      Animated.timing(opacity, { toValue: 1, duration: 250, useNativeDriver: true }),
      Animated.timing(scale, { toValue: 1, duration: 250, useNativeDriver: true }),
    ]).start();

    const t = setTimeout(() => onComplete(), 2000);
    return () => clearTimeout(t);
  }, [onComplete, opacity, scale]);

  return (
    <View style={styles.overlay} pointerEvents="auto">
      <Animated.View style={[styles.card, { opacity, transform: [{ scale }] }]}>
        <View style={styles.iconBox}>
          {iconSource != null ? (
            <Image
              source={iconSource}
              style={styles.iconImage}
              resizeMode="contain"
            />
          ) : (
            <Text style={styles.iconEmoji}>{app.icon}</Text>
          )}
        </View>
        <Text style={styles.loading}>正在启动</Text>
        <Text
          style={styles.name}
          accessibilityLabel={`${app.name} 加载中`}
        >
          {app.name}
          {dotOpacities.map((dotOpacity, i) => (
            <Animated.Text
              key={i}
              style={[
                styles.dotChar,
                i === 0 ? styles.dotCharFirst : styles.dotCharGap,
                { opacity: dotOpacity },
              ]}
            >
              ●
            </Animated.Text>
          ))}
        </Text>
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  overlay: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(0,0,0,0.6)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  card: {
    alignItems: 'center',
    gap: 10,
  },
  iconBox: {
    width: ICON_BOX_SIZE,
    height: ICON_BOX_SIZE,
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: 'rgba(0,212,170,0.3)',
    backgroundColor: '#0f1419',
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
  },
  iconImage: {
    width: ICON_IMAGE_SIZE,
    height: ICON_IMAGE_SIZE,
  },
  iconEmoji: {
    fontSize: 54,
    textAlign: 'center',
  },
  loading: {
    color: 'rgba(255,255,255,0.9)',
    fontSize: 18,
  },
  name: {
    color: colors.accent,
    fontSize: NAME_FONT,
    lineHeight: NAME_LINE_HEIGHT,
    fontWeight: '700',
    textAlign: 'center',
    ...Platform.select({
      android: { includeFontPadding: false },
      default: {},
    }),
  },
  /** 与应用名同一 Text 行内，共用 lineHeight 实现底对齐。 */
  dotChar: {
    color: colors.accent,
    fontSize: DOT_FONT,
    lineHeight: NAME_LINE_HEIGHT,
    fontWeight: '800',
    textShadowColor: colors.accent,
    textShadowOffset: { width: 0, height: 0 },
    textShadowRadius: 6,
    ...Platform.select({
      android: { includeFontPadding: false },
      default: {},
    }),
  },
  dotCharFirst: {
    marginLeft: 4,
  },
  dotCharGap: {
    marginLeft: 3,
  },
});
