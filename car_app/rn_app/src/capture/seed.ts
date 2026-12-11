import type { Clock } from '../domain/clock';
import { createInitialFlowState, type FlowState } from '../domain/flowMachine';
import { createOrder } from '../domain/order';
import type { AppInfo, PaymentMethod, ViewType } from '../domain/types';

const FIXED_SEED_TS_MS = Date.UTC(2026, 4, 7, 9, 20, 0);

function parseScene(sceneRaw: string | undefined): ViewType | null {
  const scene = (sceneRaw ?? '').trim();
  if (scene === 'home' || scene === 'checkout' || scene === 'success' || scene === 'orderDetail') {
    return scene;
  }
  return null;
}

export function createSeededClock(seedProfile: string | undefined): Clock {
  if ((seedProfile ?? '').trim() === 'seed_v1') {
    return { nowMs: () => FIXED_SEED_TS_MS };
  }
  return { nowMs: () => Date.now() };
}

export function createSeededInitialState(params: {
  captureEnabled: boolean;
  sceneRaw: string | undefined;
  seedProfile: string | undefined;
  apps: AppInfo[];
}): FlowState {
  if (!params.captureEnabled) {
    return createInitialFlowState();
  }

  const scene = parseScene(params.sceneRaw);
  const seedProfile = (params.seedProfile ?? '').trim();

  if (!scene || seedProfile !== 'seed_v1') {
    return createInitialFlowState();
  }

  const selectedApp = params.apps.find((a) => a.id === 'aroma') ?? params.apps[0] ?? null;
  if (!selectedApp) return createInitialFlowState();

  const paymentMethod: PaymentMethod = 'wechat';
  const clock = createSeededClock(seedProfile);
  const seededOrder = createOrder({
    app: selectedApp,
    paymentMethod,
    clock,
  });

  if (scene === 'home') {
    return createInitialFlowState({
      currentView: 'home',
      selectedApp: null,
      purchasedAppIds: { [selectedApp.id]: true },
      selectedPaymentMethod: paymentMethod,
      activeOrder: null,
    });
  }

  if (scene === 'checkout') {
    return createInitialFlowState({
      currentView: 'checkout',
      selectedApp,
      selectedPaymentMethod: paymentMethod,
      purchasedAppIds: {},
      activeOrder: seededOrder,
    });
  }

  if (scene === 'success') {
    return createInitialFlowState({
      currentView: 'success',
      selectedApp,
      selectedPaymentMethod: paymentMethod,
      purchasedAppIds: { [selectedApp.id]: true },
      activeOrder: seededOrder,
    });
  }

  return createInitialFlowState({
    currentView: 'orderDetail',
    selectedApp,
    selectedPaymentMethod: paymentMethod,
    purchasedAppIds: { [selectedApp.id]: true },
    activeOrder: seededOrder,
  });
}

