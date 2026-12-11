import { createContext, useContext } from 'react';

/** Pinned chrome heights in **physical window** px — Home content uses `inset / stageScale` as logical padding. */
export type HomeShellInsets = { topPx: number; bottomPx: number };

export const HomeShellInsetContext = createContext<HomeShellInsets>({ topPx: 0, bottomPx: 0 });

export function useHomeShellInsets(): HomeShellInsets {
  return useContext(HomeShellInsetContext);
}
