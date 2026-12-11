import type { AnimationStage } from './timeline';

export const paymentSuccessTimeline: AnimationStage[] = [
  {
    stage_name: 'mount',
    start_delay_ms: 0,
    duration_ms: 0,
    easing: 'linear',
  },
  {
    stage_name: 'icon_in',
    start_delay_ms: 100,
    duration_ms: 650,
    easing: 'easeOut',
    depends_on_stage: 'mount',
  },
  {
    stage_name: 'content_in',
    start_delay_ms: 200,
    duration_ms: 650,
    easing: 'easeOut',
    depends_on_stage: 'icon_in',
  },
];

