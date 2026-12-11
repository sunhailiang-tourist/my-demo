import type { Clock } from './clock';
import { createOrder } from './order';
import type { AppInfo, Order, PaymentMethod, ViewType } from './types';

export type FlowState = {
  currentView: ViewType;
  selectedApp: AppInfo | null;
  purchasedAppIds: Record<string, true>;
  launchingApp: AppInfo | null;
  selectedPaymentMethod: PaymentMethod;
  currentCategory: string;
  activeOrder: Order | null;
};

export type FlowAction =
  | { type: 'category.change'; category: string }
  | { type: 'app.open'; app: AppInfo }
  | { type: 'launchModal.complete' }
  | { type: 'nav.backToHome' }
  | { type: 'nav.back' }
  | { type: 'checkout.paymentMethod.select'; paymentMethod: PaymentMethod }
  | { type: 'checkout.placeOrder'; clock: Clock }
  | { type: 'checkout.paymentComplete' }
  | { type: 'success.viewOrder' };

export function createInitialFlowState(overrides?: Partial<FlowState>): FlowState {
  return {
    currentView: 'home',
    selectedApp: null,
    purchasedAppIds: {},
    launchingApp: null,
    currentCategory: 'atmosphere',
    selectedPaymentMethod: 'wechat',
    activeOrder: null,
    ...overrides,
  };
}

export function flowReducer(state: FlowState, action: FlowAction): FlowState {
  switch (action.type) {
    case 'category.change':
      return { ...state, currentCategory: action.category };

    case 'app.open': {
      const isPurchased = !!state.purchasedAppIds[action.app.id];
      if (isPurchased) {
        return { ...state, launchingApp: action.app };
      }
      return {
        ...state,
        selectedApp: action.app,
        currentView: 'checkout',
        activeOrder: null,
      };
    }

    case 'launchModal.complete':
      return { ...state, launchingApp: null };

    case 'checkout.paymentMethod.select':
      return { ...state, selectedPaymentMethod: action.paymentMethod };

    case 'checkout.placeOrder': {
      if (!state.selectedApp) return state;
      const order = createOrder({
        app: state.selectedApp,
        paymentMethod: state.selectedPaymentMethod,
        clock: action.clock,
      });
      return { ...state, activeOrder: order };
    }

    case 'checkout.paymentComplete': {
      if (!state.selectedApp) return { ...state, currentView: 'success' };
      return {
        ...state,
        purchasedAppIds: { ...state.purchasedAppIds, [state.selectedApp.id]: true },
        currentView: 'success',
      };
    }

    case 'success.viewOrder':
      return { ...state, currentView: 'orderDetail' };

    case 'nav.backToHome':
    case 'nav.back':
      return {
        ...state,
        currentView: 'home',
        selectedApp: null,
        activeOrder: null,
      };

    default: {
      const _exhaustive: never = action;
      return state;
    }
  }
}

