import { useMemo, useReducer, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { defaultFlags, isScreenEnabled } from './flags';
import { catalogApps } from './domain/catalog';
import { flowReducer } from './domain/flowMachine';
import { FallbackWebView } from './components/FallbackWebView';
import { useScale16x9 } from './hooks/useScale16x9';
import { colors } from './tokens/colors';
import { HomeScreen } from './screens/HomeScreen';
import { CheckoutScreen } from './screens/CheckoutScreen';
import { PaymentSuccessScreen } from './screens/PaymentSuccessScreen';
import { OrderDetailScreen } from './screens/OrderDetailScreen';
import { AppLaunchModal } from './screens/modals/AppLaunchModal';
import { createSeededClock, createSeededInitialState } from './capture/seed';

export function Root() {
  const flags = defaultFlags;
  const apps = useMemo(() => catalogApps, []);
  const captureEnabled =
    (process.env.EXPO_PUBLIC_ENABLE_CAPTURE ?? '').trim().toLowerCase() === 'true' ||
    (process.env.EXPO_PUBLIC_ENABLE_CAPTURE ?? '').trim() === '1';
  const seedProfile = process.env.EXPO_PUBLIC_SEED_PROFILE;
  const captureScene = process.env.EXPO_PUBLIC_CAPTURE_SCENE;
  const clock = useMemo(() => createSeededClock(seedProfile), [seedProfile]);
  const initialState = useMemo(
    () =>
      createSeededInitialState({
        captureEnabled,
        sceneRaw: captureScene,
        seedProfile,
        apps,
      }),
    [apps, captureEnabled, captureScene, seedProfile],
  );
  const [state, dispatch] = useReducer(flowReducer, initialState);
  const [actionDebugCount, setActionDebugCount] = useState(0);
  const [lastAction, setLastAction] = useState('none');
  const [probeTapCount, setProbeTapCount] = useState(0);
  const { stageWidth, stageHeight, horizontalPadding, verticalPadding } = useScale16x9();
  const touchDebugEnabled =
    (process.env.EXPO_PUBLIC_TOUCH_DEBUG ?? '').trim().toLowerCase() === 'true' ||
    (process.env.EXPO_PUBLIC_TOUCH_DEBUG ?? '').trim() === '1';
  const touchProbeEnabled =
    (process.env.EXPO_PUBLIC_TOUCH_PROBE ?? '').trim().toLowerCase() === 'true' ||
    (process.env.EXPO_PUBLIC_TOUCH_PROBE ?? '').trim() === '1';

  const dispatchDebug = (actionName: string, action: Parameters<typeof dispatch>[0]) => {
    if (touchDebugEnabled) {
      setActionDebugCount((v) => v + 1);
      setLastAction(actionName);
    }
    dispatch(action);
  };

  // If the active screen isn't enabled, we fallback to WebView.
  const nativeEnabledForCurrentView = isScreenEnabled(flags, state.currentView);
  if (!nativeEnabledForCurrentView) {
    return <FallbackWebView />;
  }

  return (
    <View style={styles.root}>
      <View
        style={[
          styles.stageShell,
          touchDebugEnabled
            ? null
            : {
                paddingLeft: horizontalPadding,
                paddingRight: horizontalPadding,
                paddingTop: verticalPadding,
                paddingBottom: verticalPadding,
              },
        ]}
      >
        <View
          style={[
            styles.stage,
            touchDebugEnabled ? styles.stageDebugFill : { width: stageWidth, height: stageHeight },
          ]}
        >
          {state.currentView === 'home' && (
            <HomeScreen
              apps={apps}
              purchasedAppIds={state.purchasedAppIds}
              category={state.currentCategory}
              onCategoryChange={(category) =>
                dispatchDebug('category.change', { type: 'category.change', category })
              }
              onAppOpen={(app) => dispatchDebug('app.open', { type: 'app.open', app })}
            />
          )}

          {state.currentView === 'checkout' && state.selectedApp && (
            <CheckoutScreen
              app={state.selectedApp}
              order={state.activeOrder}
              selectedPaymentMethod={state.selectedPaymentMethod}
              onBack={() => dispatchDebug('nav.back', { type: 'nav.back' })}
              onSelectPaymentMethod={(paymentMethod) =>
                dispatchDebug('checkout.paymentMethod.select', {
                  type: 'checkout.paymentMethod.select',
                  paymentMethod,
                })
              }
              onPlaceOrder={() =>
                dispatchDebug('checkout.placeOrder', { type: 'checkout.placeOrder', clock })
              }
              onPaymentComplete={() =>
                dispatchDebug('checkout.paymentComplete', {
                  type: 'checkout.paymentComplete',
                })
              }
            />
          )}

          {state.currentView === 'success' && state.activeOrder && state.selectedApp && (
            <PaymentSuccessScreen
              order={state.activeOrder}
              app={state.selectedApp}
              onBackToHome={() =>
                dispatchDebug('nav.backToHome', { type: 'nav.backToHome' })
              }
              onViewOrder={() =>
                dispatchDebug('success.viewOrder', { type: 'success.viewOrder' })
              }
            />
          )}

          {state.currentView === 'orderDetail' && state.activeOrder && state.selectedApp && (
            <OrderDetailScreen
              order={state.activeOrder}
              app={state.selectedApp}
              onBack={() => dispatchDebug('nav.backToHome', { type: 'nav.backToHome' })}
            />
          )}

          {state.launchingApp && (
            <AppLaunchModal
              app={state.launchingApp}
              onComplete={() =>
                dispatchDebug('launchModal.complete', {
                  type: 'launchModal.complete',
                })
              }
            />
          )}
        </View>
        {touchDebugEnabled ? (
          <View pointerEvents="none" style={styles.touchDebugOverlay}>
            <Text style={styles.touchDebugText}>
              view={state.currentView} actions={actionDebugCount} last={lastAction} probe={probeTapCount}
            </Text>
          </View>
        ) : null}
        {touchProbeEnabled ? (
          <Pressable
            style={styles.touchProbe}
            onPress={() => {
              console.log('[touch-debug] probe press');
              setProbeTapCount((v) => v + 1);
            }}
          >
            <Text style={styles.touchProbeText}>TOUCH PROBE</Text>
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: '#000000',
  },
  stageShell: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#000000',
  },
  stage: {
    backgroundColor: colors.stageBg,
    overflow: 'hidden',
  },
  stageDebugFill: {
    width: '100%',
    height: '100%',
  },
  touchDebugOverlay: {
    position: 'absolute',
    top: 12,
    left: 12,
    backgroundColor: 'rgba(0,0,0,0.6)',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  touchDebugText: {
    color: '#7CFC00',
    fontSize: 12,
    fontFamily: 'monospace',
  },
  touchProbe: {
    position: 'absolute',
    right: 12,
    top: 12,
    width: 120,
    height: 42,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#7CFC00',
    backgroundColor: 'rgba(0, 0, 0, 0.55)',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 20,
  },
  touchProbeText: {
    color: '#7CFC00',
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 0.5,
  },
});

