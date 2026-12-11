import type { ReactNode } from 'react';
import React, { createContext, useContext } from 'react';

type StageScaleValue = { scale: number };

const StageScaleContext = createContext<StageScaleValue>({ scale: 1 });

export function StageScaleProvider(props: { scale: number; children: ReactNode }) {
  return (
    <StageScaleContext.Provider value={{ scale: props.scale }}>
      {props.children}
    </StageScaleContext.Provider>
  );
}

export function useStageScale(): StageScaleValue {
  return useContext(StageScaleContext);
}

