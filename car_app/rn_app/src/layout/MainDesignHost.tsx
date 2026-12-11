import type { ReactNode } from 'react';
import React from 'react';
import { Dimensions, StyleSheet, Text, useWindowDimensions, View } from 'react-native';

import { colors } from '../tokens/colors';

import {
  DESIGN_HEIGHT,
  DESIGN_WIDTH,
  computeDesignScale,
  resolveDesignScaleMode,
} from './designScale';
import { StageRadialBackdrop } from './StageRadialBackdrop';
import { StageScaleProvider } from './StageScaleContext';

type Props = { children: ReactNode };

function showDesignFrameOverlay(): boolean {
  const v = (process.env.EXPO_PUBLIC_SHOW_DESIGN_FRAME ?? '').trim().toLowerCase();
  return v === '1' || v === 'true' || v === 'yes';
}

export function MainDesignHost({ children }: Props) {
  const { width, height } = useWindowDimensions();
  const screen = Dimensions.get('screen');
  const scaleMode = resolveDesignScaleMode(width, height);
  const scale = computeDesignScale(width, height);
  const showDevFrame = __DEV__ && showDesignFrameOverlay();

  if (!Number.isFinite(scale) || scale === 1) {
    return <StageScaleProvider scale={1}>{children}</StageScaleProvider>;
  }

  const frameWidth = DESIGN_WIDTH * scale;
  const frameHeight = DESIGN_HEIGHT * scale;

  const deltaX = Math.max(0, (screen.width ?? width) - width);
  const deltaY = Math.max(0, (screen.height ?? height) - height);

  // RN scale/rotate are center-origin. Convert to top-left origin by translating to center,
  // scaling, then translating back.
  const originFix = [
    { translateX: -DESIGN_WIDTH / 2 },
    { translateY: -DESIGN_HEIGHT / 2 },
    { scale },
    { translateX: DESIGN_WIDTH / 2 },
    { translateY: DESIGN_HEIGHT / 2 },
  ] as const;

  return (
    <StageScaleProvider scale={scale}>
      <View style={styles.host} pointerEvents="box-none">
        <StageRadialBackdrop gradientId="mainDesignHostRadial" />
        <View
          style={[styles.frame, { width: frameWidth, height: frameHeight }]}
          pointerEvents="box-none"
        >
          <View style={styles.canvas} pointerEvents="box-none" collapsable={false}>
            <View style={[styles.designSurface, { transform: originFix }]} collapsable={false}>
              {children}
              {showDevFrame ? (
                <View pointerEvents="none" style={styles.devOverlay}>
                  <View style={styles.devCanvasBorder} />
                  <View style={styles.devOriginDot} />
                  <Text style={styles.devText}>
                    {`win=${width.toFixed(0)}x${height.toFixed(0)} screen=${(screen.width ?? 0).toFixed(0)}x${(screen.height ?? 0).toFixed(0)} d=${deltaX.toFixed(0)},${deltaY.toFixed(
                      0,
                    )} mode=${scaleMode} scale=${scale.toFixed(4)}`}
                  </Text>
                </View>
              ) : null}
            </View>
          </View>
        </View>
      </View>
    </StageScaleProvider>
  );
}

const styles = StyleSheet.create({
  host: {
    flex: 1,
    alignItems: 'center',
    // Top-align scaled frame so any residual letterbox (contain) sits at bottom, not split top/bottom.
    justifyContent: 'flex-start',
    overflow: 'hidden',
    backgroundColor: colors.surface1,
  },
  frame: {
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
  },
  canvas: {
    width: '100%',
    height: '100%',
    overflow: 'hidden',
  },
  designSurface: {
    width: DESIGN_WIDTH,
    height: DESIGN_HEIGHT,
  },
  devOverlay: {
    ...StyleSheet.absoluteFillObject,
    zIndex: 9999,
    ...(({ elevation: 9999 } as unknown) as object),
  },
  devCanvasBorder: {
    ...StyleSheet.absoluteFillObject,
    borderWidth: 4,
    borderColor: 'rgba(255,0,0,1)',
  },
  devOriginDot: {
    position: 'absolute',
    left: -2,
    top: -2,
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: 'rgba(0,255,0,0.85)',
  },
  devText: {
    position: 'absolute',
    left: 8,
    top: 8,
    color: 'rgba(255,255,255,0.85)',
    fontSize: 12,
    backgroundColor: 'rgba(0,0,0,0.35)',
    paddingHorizontal: 6,
    paddingVertical: 3,
  },
});

