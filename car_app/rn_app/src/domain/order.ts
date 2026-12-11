import type { Clock } from './clock';
import type { AppInfo, Order, PaymentMethod } from './types';

export function createOrder(params: {
  app: AppInfo;
  paymentMethod: PaymentMethod;
  clock: Clock;
}): Order {
  const createdAtMs = params.clock.nowMs();
  const orderNumber = `ORD${String(createdAtMs).slice(-10)}`;

  return {
    orderNumber,
    createdAtMs,
    paymentMethod: params.paymentMethod,
    appId: params.app.id,
    amount: params.app.requiredDevice.price,
  };
}

