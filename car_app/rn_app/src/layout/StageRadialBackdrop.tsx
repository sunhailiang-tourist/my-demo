import { useState } from 'react';
import { LayoutChangeEvent, StyleSheet, View } from 'react-native';
import Svg, { Defs, RadialGradient, Rect, Stop } from 'react-native-svg';

type Props = { gradientId: string };

/**
 * Matches `HomeBackground` / HomeNew.tsx radial vignette:
 * `ellipse at top … from-[#262c38]/40 via-[#11131a]/80 to-[#0b0c10]`
 * Use unique `gradientId` when multiple instances mount together.
 */
export function StageRadialBackdrop({ gradientId }: Props) {
  const [size, setSize] = useState({ w: 1, h: 1 });

  const onLayout = (e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    if (width > 0 && height > 0) setSize({ w: width, h: height });
  };

  return (
    <View style={StyleSheet.absoluteFillObject} pointerEvents="none" onLayout={onLayout}>
      <Svg pointerEvents="none" width={size.w} height={size.h}>
        <Defs>
          <RadialGradient
            id={gradientId}
            cx="50%"
            cy="0%"
            rx="85%"
            ry="58%"
            fx="50%"
            fy="0%"
          >
            <Stop offset="0%" stopColor="#262c38" stopOpacity={0.4} />
            <Stop offset="55%" stopColor="#11131a" stopOpacity={0.8} />
            <Stop offset="100%" stopColor="#0b0c10" stopOpacity={1} />
          </RadialGradient>
        </Defs>
        <Rect x={0} y={0} width={size.w} height={size.h} fill={`url(#${gradientId})`} />
      </Svg>
    </View>
  );
}
