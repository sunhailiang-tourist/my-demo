import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Animated,
  Easing,
  LayoutChangeEvent,
  Platform,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import Svg, { Circle, Defs, RadialGradient, Rect, Stop } from 'react-native-svg';

import type { AppInfo } from '../domain/types';
import { collectCatalogImageUris } from '../bootstrap/collectPrefetchUris';
import { prefetchRemoteImagesStrict } from '../bootstrap/prefetchStaticAssets';
import { hideNativeSplashWhenJsReady } from '../../splash-init';
import { SPLASH_ENTER_MS } from '../animation/splashTransition';

type Props = {
  apps: AppInfo[];
  onComplete: () => void;
};

/** Match web: minimum visible time before handoff to home (home crossfade is in Root). */
const MIN_VISIBLE_MS = 2500;
/** Per-URL ceiling while prefetching in parallel (weak CDN / large images). */
const PER_URI_PREFETCH_TIMEOUT_MS = 45_000;

function delay(ms: number) {
  return new Promise<void>((resolve) => setTimeout(resolve, ms));
}

/** Yield so the loading surface can paint before heavy prefetch work. */
function afterPaint(): Promise<void> {
  return new Promise((resolve) => {
    requestAnimationFrame(() => requestAnimationFrame(() => resolve()));
  });
}

function SplashRadialBackground() {
  const [size, setSize] = useState({ w: 1, h: 1 });
  const onLayout = (e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    if (width > 0 && height > 0) setSize({ w: width, h: height });
  };
  return (
    <View style={StyleSheet.absoluteFill} pointerEvents="none" onLayout={onLayout}>
      <Svg pointerEvents="none" width={size.w} height={size.h}>
        <Defs>
          <RadialGradient
            id="splashRadial"
            cx="50%"
            cy="50%"
            rx="70%"
            ry="70%"
            fx="50%"
            fy="50%"
          >
            <Stop offset="0%" stopColor="#00d4aa" stopOpacity={0.1} />
            <Stop offset="50%" stopColor="#11131a" stopOpacity={0.8} />
            <Stop offset="100%" stopColor="#0b0c10" stopOpacity={1} />
          </RadialGradient>
        </Defs>
        <Rect x={0} y={0} width={size.w} height={size.h} fill="url(#splashRadial)" />
      </Svg>
    </View>
  );
}

export function SplashScreen({ apps, onComplete }: Props) {
  const uris = useMemo(() => collectCatalogImageUris(apps), [apps]);
  const exitingRef = useRef(false);
  const [bootstrapAttempt, setBootstrapAttempt] = useState(0);
  const [prefetchFailed, setPrefetchFailed] = useState(false);

  /** 0 → 1 after layout: soft handoff from native #11131a (hideAsync is instant). */
  const enterOpacity = useRef(new Animated.Value(0)).current;
  const handoffStarted = useRef(false);

  const logoScale = useRef(new Animated.Value(1)).current;
  const logoOpacity = useRef(new Animated.Value(1)).current;
  const outerSpin = useRef(new Animated.Value(0)).current;
  const innerSpin = useRef(new Animated.Value(0)).current;
  const dotPulse = useRef(new Animated.Value(0)).current;
  const titleY = useRef(new Animated.Value(0)).current;
  const titleOpacity = useRef(new Animated.Value(1)).current;
  const shineX = useRef(new Animated.Value(0)).current;
  const subtitleOpacity = useRef(new Animated.Value(0.85)).current;
  const dotsOpacity = useRef(new Animated.Value(0)).current;
  const progressTrackOpacity = useRef(new Animated.Value(1)).current;
  const progressWidth = useRef(new Animated.Value(0)).current;
  const progressShimmer = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    Animated.loop(
      Animated.timing(outerSpin, {
        toValue: 1,
        duration: 8000,
        easing: Easing.linear,
        useNativeDriver: true,
      }),
    ).start();

    Animated.loop(
      Animated.timing(innerSpin, {
        toValue: 1,
        duration: 4000,
        easing: Easing.linear,
        useNativeDriver: true,
      }),
    ).start();

    Animated.loop(
      Animated.sequence([
        Animated.timing(dotPulse, {
          toValue: 1,
          duration: 1000,
          easing: Easing.inOut(Easing.ease),
          useNativeDriver: true,
        }),
        Animated.timing(dotPulse, {
          toValue: 0,
          duration: 1000,
          easing: Easing.inOut(Easing.ease),
          useNativeDriver: true,
        }),
      ]),
    ).start();

    const shineLoop = Animated.loop(
      Animated.sequence([
        Animated.timing(shineX, {
          toValue: 1,
          duration: 2000,
          easing: Easing.inOut(Easing.ease),
          useNativeDriver: true,
        }),
        Animated.delay(1000),
      ]),
    );
    shineLoop.start();

    Animated.timing(subtitleOpacity, {
      toValue: 1,
      duration: 600,
      delay: 200,
      useNativeDriver: true,
    }).start();

    Animated.loop(
      Animated.sequence([
        Animated.timing(dotsOpacity, {
          toValue: 1,
          duration: 500,
          easing: Easing.linear,
          useNativeDriver: true,
        }),
        Animated.timing(dotsOpacity, {
          toValue: 0,
          duration: 500,
          easing: Easing.linear,
          useNativeDriver: true,
        }),
      ]),
    ).start();

    Animated.parallel([
      Animated.timing(progressWidth, {
        toValue: 1,
        duration: 2000,
        delay: 120,
        easing: Easing.inOut(Easing.ease),
        useNativeDriver: false,
      }),
    ]).start();

    Animated.loop(
      Animated.timing(progressShimmer, {
        toValue: 1,
        duration: 1500,
        easing: Easing.linear,
        useNativeDriver: true,
      }),
    ).start();

    return () => {
      shineLoop.stop();
    };
  }, [
    dotPulse,
    dotsOpacity,
    innerSpin,
    logoOpacity,
    logoScale,
    outerSpin,
    progressShimmer,
    progressTrackOpacity,
    progressWidth,
    shineX,
    subtitleOpacity,
    titleOpacity,
    titleY,
  ]);

  useEffect(() => {
    let cancelled = false;
    setPrefetchFailed(false);

    const run = async () => {
      exitingRef.current = false;
      await afterPaint();
      if (cancelled) return;

      const prefetchPromise = prefetchRemoteImagesStrict(uris, PER_URI_PREFETCH_TIMEOUT_MS);
      const [prefetchResult] = await Promise.all([
        prefetchPromise,
        delay(bootstrapAttempt === 0 ? MIN_VISIBLE_MS : 0),
      ]);

      if (cancelled) return;

      if (!prefetchResult.ok) {
        setPrefetchFailed(true);
        return;
      }

      exitingRef.current = true;
      // 淡出由 Root 统一 crossfade，避免与 SplashScreen 内层 opacity 叠乘导致生硬
      onComplete();
    };

    run();
    return () => {
      cancelled = true;
    };
  }, [bootstrapAttempt, onComplete, uris]);

  const outerRotate = outerSpin.interpolate({
    inputRange: [0, 1],
    outputRange: ['0deg', '360deg'],
  });
  const innerRotate = innerSpin.interpolate({
    inputRange: [0, 1],
    outputRange: ['0deg', '-360deg'],
  });

  const dotScale = dotPulse.interpolate({
    inputRange: [0, 1],
    outputRange: [1, 1.2],
  });
  const dotOpacity = dotPulse.interpolate({
    inputRange: [0, 1],
    outputRange: [0.5, 1],
  });

  const barWidth = progressWidth.interpolate({
    inputRange: [0, 1],
    outputRange: [0, 240],
  });

  const shimmerTranslate = progressShimmer.interpolate({
    inputRange: [0, 1],
    outputRange: [-120, 360],
  });

  const titleShineTranslate = shineX.interpolate({
    inputRange: [0, 1],
    outputRange: [-200, 400],
  });

  const onSplashSurfaceLayout = (e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    if (width <= 0 || height <= 0 || handoffStarted.current) return;
    handoffStarted.current = true;
    hideNativeSplashWhenJsReady();
    Animated.timing(enterOpacity, {
      toValue: 1,
      duration: SPLASH_ENTER_MS,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: true,
    }).start();
  };

  return (
    <Animated.View
      onLayout={onSplashSurfaceLayout}
      style={[styles.root, { opacity: enterOpacity }]}
    >
      <SplashRadialBackground />

      <View style={styles.centerContent}>
        <Animated.View
          style={[
            styles.logoWrap,
            {
              opacity: logoOpacity,
              transform: [{ scale: logoScale }],
            },
          ]}
        >
          <Animated.View style={[styles.ringAbs, { transform: [{ rotate: outerRotate }] }]}>
            <Svg pointerEvents="none" width={128} height={128} viewBox="0 0 100 100">
              <Circle
                cx={50}
                cy={50}
                r={48}
                fill="none"
                stroke="#3c4150"
                strokeWidth={1}
                strokeDasharray="4 8"
              />
            </Svg>
          </Animated.View>
          <Animated.View style={[styles.ringAbs, { transform: [{ rotate: innerRotate }] }]}>
            <Svg pointerEvents="none" width={128} height={128} viewBox="0 0 100 100">
              <Circle
                cx={50}
                cy={50}
                r={40}
                fill="none"
                stroke="#00d4aa"
                strokeWidth={2}
                strokeDasharray="60 120"
                strokeLinecap="round"
              />
            </Svg>
          </Animated.View>
          <Animated.View
            style={[
              styles.centerDot,
              {
                opacity: dotOpacity,
                transform: [{ scale: dotScale }],
              },
            ]}
          />
        </Animated.View>

        <View style={styles.titleClip}>
          <Animated.View
            style={{
              opacity: titleOpacity,
              transform: [{ translateY: titleY }],
            }}
          >
            <View style={styles.titleRow}>
              <Text style={styles.title}>JDO BYOD 应用</Text>
              <Animated.View
                pointerEvents="none"
                style={[
                  styles.shineSweep,
                  { transform: [{ translateX: titleShineTranslate }, { skewX: '-12deg' }] },
                ]}
              />
            </View>
          </Animated.View>
        </View>

        <Animated.View style={[styles.subtitleRow, { opacity: subtitleOpacity }]}>
          <Text style={[styles.subtitle, { fontFamily: monoFont }]}>系统初始化中</Text>
          <Animated.Text style={[styles.subtitleDots, { opacity: dotsOpacity, fontFamily: monoFont }]}>
            ...
          </Animated.Text>
        </Animated.View>

        <Animated.View style={[styles.progressTrack, { opacity: progressTrackOpacity }]}>
          <Animated.View style={[styles.progressFill, { width: barWidth }]}>
            <Animated.View
              style={[
                styles.progressShimmer,
                { transform: [{ translateX: shimmerTranslate }] },
              ]}
            />
          </Animated.View>
        </Animated.View>

        {prefetchFailed ? (
          <View style={styles.retryBlock}>
            <Text style={styles.retryHint}>目录图片未全部就绪，请检查网络后重试</Text>
            <TouchableOpacity
              accessibilityRole="button"
              accessibilityLabel="重试加载资源"
              activeOpacity={0.85}
              style={styles.retryBtn}
              onPress={() => {
                exitingRef.current = false;
                setPrefetchFailed(false);
                setBootstrapAttempt((n) => n + 1);
              }}
            >
              <Text style={styles.retryBtnText}>重试</Text>
            </TouchableOpacity>
          </View>
        ) : null}
      </View>
    </Animated.View>
  );
}

const monoFont = Platform.select({
  ios: 'Menlo',
  android: 'monospace',
  default: 'monospace',
});

const styles = StyleSheet.create({
  root: {
    ...StyleSheet.absoluteFillObject,
    zIndex: 50,
    backgroundColor: '#11131a',
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'center',
  },
  centerContent: {
    alignItems: 'center',
    position: 'relative',
  },
  logoWrap: {
    width: 128,
    height: 128,
    marginBottom: 32,
    alignItems: 'center',
    justifyContent: 'center',
  },
  ringAbs: {
    position: 'absolute',
    width: 128,
    height: 128,
  },
  centerDot: {
    width: 16,
    height: 16,
    borderRadius: 8,
    backgroundColor: '#00d4aa',
    shadowColor: '#00d4aa',
    shadowOffset: { width: 0, height: 0 },
    shadowOpacity: 0.8,
    shadowRadius: 12,
    elevation: 8,
  },
  titleClip: {
    overflow: 'hidden',
    alignItems: 'center',
  },
  titleRow: {
    position: 'relative',
    overflow: 'hidden',
  },
  title: {
    color: '#e2e4e9',
    fontSize: 30,
    fontWeight: '500',
    letterSpacing: 6,
  },
  shineSweep: {
    position: 'absolute',
    left: 0,
    top: 0,
    bottom: 0,
    width: 120,
    backgroundColor: 'rgba(255,255,255,0.18)',
    ...(Platform.OS === 'ios' ? { mixBlendMode: 'overlay' as const } : {}),
  },
  subtitleRow: {
    marginTop: 24,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  subtitle: {
    color: 'rgba(0,212,170,0.7)',
    fontSize: 14,
    letterSpacing: 4,
  },
  subtitleDots: {
    color: 'rgba(0,212,170,0.7)',
    fontSize: 14,
  },
  progressTrack: {
    marginTop: 32,
    height: 2,
    width: 240,
    borderRadius: 999,
    backgroundColor: '#3c4150',
    overflow: 'hidden',
  },
  progressFill: {
    height: 2,
    borderRadius: 999,
    overflow: 'hidden',
    backgroundColor: 'transparent',
  },
  progressShimmer: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    width: 120,
    backgroundColor: 'rgba(0,212,170,0.35)',
    opacity: 0.9,
  },
  retryBlock: {
    marginTop: 28,
    alignItems: 'center',
    paddingHorizontal: 24,
    maxWidth: 320,
  },
  retryHint: {
    color: 'rgba(226,228,233,0.85)',
    fontSize: 13,
    lineHeight: 20,
    textAlign: 'center',
    marginBottom: 16,
  },
  retryBtn: {
    borderWidth: 1,
    borderColor: '#00d4aa',
    borderRadius: 999,
    paddingVertical: 10,
    paddingHorizontal: 28,
    backgroundColor: 'rgba(0,212,170,0.12)',
  },
  retryBtnText: {
    color: '#00d4aa',
    fontSize: 15,
    fontWeight: '700',
    letterSpacing: 1,
  },
});
