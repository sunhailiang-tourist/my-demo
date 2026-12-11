export type AnimationStage = {
  stage_name: string;
  start_delay_ms: number;
  duration_ms: number;
  easing: 'linear' | 'easeOut' | 'easeInOut';
  depends_on_stage?: string;
};

export type TimelineTraceEvent = {
  stage: string;
  t_ms: number;
};

export type TimelineTrace = {
  screen: string;
  started_at_ms: number;
  events: TimelineTraceEvent[];
};

export function createTimelineTrace(screen: string): TimelineTrace {
  return { screen, started_at_ms: Date.now(), events: [] };
}

export function recordTimelineEvent(trace: TimelineTrace, stage: string) {
  trace.events.push({ stage, t_ms: Date.now() });
}

export function maybePrintTimelineTrace(trace: TimelineTrace) {
  const enabled =
    (process.env.EXPO_PUBLIC_ANIM_TRACE ?? '').trim().toLowerCase() === '1' ||
    (process.env.EXPO_PUBLIC_ANIM_TRACE ?? '').trim().toLowerCase() === 'true';

  if (!enabled || !__DEV__) return;

  // eslint-disable-next-line no-console
  console.log(
    `[anim-trace] ${trace.screen} ` +
      JSON.stringify(
        {
          screen: trace.screen,
          started_at_ms: trace.started_at_ms,
          events: trace.events.map((e) => ({ ...e, delta_ms: e.t_ms - trace.started_at_ms })),
        },
        null,
        2,
      ),
  );
}

