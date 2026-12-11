import { StyleSheet, View } from 'react-native';

import { StageRadialBackdrop } from '../../layout/StageRadialBackdrop';

/**
 * Radial vignette matching `HomeNew.tsx`:
 * `bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-[#262c38]/40 via-[#11131a]/80 to-[#0b0c10]`
 */
export function HomeBackground() {
  return (
    <View style={StyleSheet.absoluteFillObject} pointerEvents="none">
      <StageRadialBackdrop gradientId="homeRadial" />
    </View>
  );
}
