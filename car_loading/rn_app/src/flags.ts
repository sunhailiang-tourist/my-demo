export type FeatureFlags = {
  native_screen_enabled: boolean;
  native_home_enabled: boolean;
  native_checkout_enabled: boolean;
  native_success_enabled: boolean;
  native_order_detail_enabled: boolean;
};

function parseBoolEnv(value: string | undefined, fallback: boolean): boolean {
  if (value == null) return fallback;
  const v = value.trim().toLowerCase();
  if (v === '1' || v === 'true' || v === 'yes' || v === 'on') return true;
  if (v === '0' || v === 'false' || v === 'no' || v === 'off') return false;
  return fallback;
}

export const defaultFlags: FeatureFlags = {
  native_screen_enabled: parseBoolEnv(
    process.env.EXPO_PUBLIC_NATIVE_SCREEN_ENABLED,
    true,
  ),
  native_home_enabled: parseBoolEnv(process.env.EXPO_PUBLIC_NATIVE_HOME_ENABLED, true),
  native_checkout_enabled: parseBoolEnv(
    process.env.EXPO_PUBLIC_NATIVE_CHECKOUT_ENABLED,
    true,
  ),
  native_success_enabled: parseBoolEnv(
    process.env.EXPO_PUBLIC_NATIVE_SUCCESS_ENABLED,
    true,
  ),
  native_order_detail_enabled: parseBoolEnv(
    process.env.EXPO_PUBLIC_NATIVE_ORDER_DETAIL_ENABLED,
    true,
  ),
};

export function isScreenEnabled(flags: FeatureFlags, screen: 'home' | 'checkout' | 'success' | 'orderDetail'): boolean {
  if (!flags.native_screen_enabled) return false;
  switch (screen) {
    case 'home':
      return flags.native_home_enabled;
    case 'checkout':
      return flags.native_checkout_enabled;
    case 'success':
      return flags.native_success_enabled;
    case 'orderDetail':
      return flags.native_order_detail_enabled;
    default: {
      const _exhaustive: never = screen;
      return _exhaustive;
    }
  }
}

