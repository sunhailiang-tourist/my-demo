import { useMemo } from 'react';
import { useWindowDimensions } from 'react-native';

const BASE_STAGE_WIDTH = 1920;
const BASE_STAGE_HEIGHT = 1080;

export function useScale16x9() {
  const { width: viewportWidth, height: viewportHeight } = useWindowDimensions();

  return useMemo(() => {
    const targetAspect = BASE_STAGE_WIDTH / BASE_STAGE_HEIGHT;
    const viewportAspect = viewportWidth / viewportHeight;

    if (viewportAspect > targetAspect) {
      const stageHeight = viewportHeight;
      const stageWidth = Math.round(stageHeight * targetAspect);
      const horizontalPadding = Math.max(0, (viewportWidth - stageWidth) / 2);
      return { stageWidth, stageHeight, horizontalPadding, verticalPadding: 0 };
    }

    const stageWidth = viewportWidth;
    const stageHeight = Math.round(stageWidth / targetAspect);
    const verticalPadding = Math.max(0, (viewportHeight - stageHeight) / 2);
    return { stageWidth, stageHeight, horizontalPadding: 0, verticalPadding };
  }, [viewportWidth, viewportHeight]);
}

