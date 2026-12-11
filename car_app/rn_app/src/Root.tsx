import { useCallback, useMemo, useReducer, useRef, useState } from 'react';
import { Animated, Easing, LayoutChangeEvent, StyleSheet, View } from 'react-native';

import { catalogApps } from './domain/catalog';
import { flowReducer } from './domain/flowMachine';
import { colors } from './tokens/colors';
import { HomeScreen } from './screens/HomeScreen';
import { CheckoutScreen } from './screens/CheckoutScreen';
import { PaymentSuccessScreen } from './screens/PaymentSuccessScreen';
import { OrderDetailScreen } from './screens/OrderDetailScreen';
import { AppLaunchModal } from './screens/modals/AppLaunchModal';
import { SplashScreen } from './screens/SplashScreen';
import { hideNativeSplashWhenJsReady } from '../splash-init';
import { createSeededClock, createSeededInitialState } from './capture/seed';
import { MainDesignHost } from './layout/MainDesignHost';
import { StageRadialBackdrop } from './layout/StageRadialBackdrop';
import { HomeBottomNav } from './screens/home/HomeChromeBars';
import { HomeShellInsetContext } from './screens/home/HomeShellInsetContext';
import { SPLASH_EXIT_MS } from './animation/splashTransition';

export function Root() {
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
  const [splashDone, setSplashDone] = useState(false);
  const [mainMounted, setMainMounted] = useState(false);
  const [splashVisible, setSplashVisible] = useState(true);
  const transition = useRef(new Animated.Value(0)).current; // 0 = splash, 1 = home

  const onSplashComplete = useCallback(() => {
    if (splashDone) return;
    setSplashDone(true);
    setMainMounted(true);
    Animated.timing(transition, {
      toValue: 1,
      duration: SPLASH_EXIT_MS,
      easing: Easing.inOut(Easing.cubic),
      useNativeDriver: true,
    }).start(({ finished }) => {
      if (finished) setSplashVisible(false);
    });
  }, [splashDone, transition]);
  const onHomeFocusConsumed = useCallback(() => {
    dispatch({ type: 'home.focus.consume' });
  }, []);

  const homeActive = state.currentView === 'home';
  const [dockMeasuredPx, setDockMeasuredPx] = useState(0);

  const shellInsets = useMemo(
    () => ({
      topPx: 0,
      bottomPx: homeActive ? dockMeasuredPx : 0,
    }),
    [homeActive, dockMeasuredPx],
  );

  const onPinnedDockLayout = useCallback((e: LayoutChangeEvent) => {
    const h = Math.round(e.nativeEvent.layout.height);
    setDockMeasuredPx((prev) => (h !== prev ? h : prev));
  }, []);

  const onRootLayout = useCallback((e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    if (width > 0 && height > 0) hideNativeSplashWhenJsReady();
  }, []);

  return (
    <View style={styles.root} onLayout={onRootLayout}>
      {/*
        Defer heavy home tree until splash exit — keeps JS thread free so loading UI paints sooner.
        Crossfade still hides mount jank (800ms fade-in).
      */}
      {mainMounted ? (
      <Animated.View
        style={[
          styles.stageShell,
          {
            opacity: transition,
            transform: [
              {
                scale: transition.interpolate({
                  inputRange: [0, 1],
                  outputRange: [0.98, 1],
                }),
              },
            ],
          },
        ]}
        pointerEvents={splashVisible ? 'none' : 'auto'}
      >
          <View style={styles.stageShellBackdrop} pointerEvents="none">
            <StageRadialBackdrop gradientId="rootStageBleed" />
          </View>
          <HomeShellInsetContext.Provider value={shellInsets}>
            <View style={styles.stageContentWrap}>
            <MainDesignHost>
              <View style={styles.stage}>
              {/*
                Home 常驻底层：`display: 'none'` 隐藏（不用 opacity），避免叠层与结账等页互相影响。
              */}
              <View
                style={[styles.stageLayer, !homeActive && styles.stageLayerHidden]}
                pointerEvents={homeActive ? 'auto' : 'none'}
              >
                <HomeScreen
                  apps={apps}
                  purchasedAppIds={state.purchasedAppIds}
                  category={state.currentCategory}
                  focusAppId={state.homeFocusAppId}
                  onHomeFocusConsumed={onHomeFocusConsumed}
                  onCategoryChange={(category) => dispatch({ type: 'category.change', category })}
                  onAppOpen={(app) => dispatch({ type: 'app.open', app })}
                />
              </View>

              {state.currentView === 'checkout' && state.selectedApp && (
                <View style={[styles.stageLayer, styles.stageLayerAbove]}>
                  <CheckoutScreen
                    app={state.selectedApp}
                    order={state.activeOrder}
                    selectedPaymentMethod={state.selectedPaymentMethod}
                    onBack={() => dispatch({ type: 'nav.back' })}
                    onSelectPaymentMethod={(paymentMethod) =>
                      dispatch({
                        type: 'checkout.paymentMethod.select',
                        paymentMethod,
                      })
                    }
                    onPlaceOrder={() => dispatch({ type: 'checkout.placeOrder', clock })}
                    onPaymentComplete={() =>
                      dispatch({
                        type: 'checkout.paymentComplete',
                      })
                    }
                  />
                </View>
              )}

              {state.launchingApp && (
                <View style={styles.launchOverlay}>
                  <AppLaunchModal
                    app={state.launchingApp}
                    onComplete={() =>
                      dispatch({
                        type: 'launchModal.complete',
                      })
                    }
                  />
                </View>
              )}
            </View>
          </MainDesignHost>

          {state.currentView === 'success' && state.activeOrder && state.selectedApp ? (
            <View style={[styles.fullViewportLayer, styles.fullViewportSuccess]} pointerEvents="auto">
              <PaymentSuccessScreen
                order={state.activeOrder}
                app={state.selectedApp}
                onBackToHome={() => dispatch({ type: 'nav.backToHome' })}
                onViewOrder={() => dispatch({ type: 'success.viewOrder' })}
              />
            </View>
          ) : null}

          {state.currentView === 'orderDetail' && state.activeOrder && state.selectedApp ? (
            <View style={[styles.fullViewportLayer, styles.fullViewportOrder]} pointerEvents="auto">
              <OrderDetailScreen
                order={state.activeOrder}
                app={state.selectedApp}
                onBack={() => dispatch({ type: 'nav.backToHome' })}
              />
            </View>
          ) : null}

          {homeActive ? (
            <View pointerEvents="box-none" style={styles.homeDockOverlay}>
              <View pointerEvents="auto" style={styles.homeDockPinned} onLayout={onPinnedDockLayout}>
                <HomeBottomNav />
              </View>
            </View>
          ) : null}

            </View>
          </HomeShellInsetContext.Provider>
      </Animated.View>
      ) : null}

      {splashVisible ? (
        <Animated.View
          style={[
            styles.splashOverlay,
            {
              opacity: transition.interpolate({
                inputRange: [0, 1],
                outputRange: [1, 0],
              }),
              transform: [
                {
                  scale: transition.interpolate({
                    inputRange: [0, 1],
                    outputRange: [1, 1.04],
                  }),
                },
              ],
            },
          ]}
          pointerEvents={splashDone ? 'none' : 'auto'}
        >
          <SplashScreen apps={apps} onComplete={onSplashComplete} />
        </Animated.View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  /** Same as home / design host so letterbox bands are not flat black. */
  root: {
    flex: 1,
    backgroundColor: colors.surface1,
  },
  stageShellBackdrop: {
    ...StyleSheet.absoluteFillObject,
    zIndex: 0,
  },
  stageContentWrap: {
    flex: 1,
    zIndex: 1,
    position: 'relative',
  },
  /** 全屏叠层页铺满物理视口，避免落在缩放画布内产生底部黑边。 */
  fullViewportLayer: {
    ...StyleSheet.absoluteFillObject,
    zIndex: 3,
  },
  fullViewportSuccess: {
    backgroundColor: '#1a222c',
  },
  fullViewportOrder: {
    backgroundColor: colors.surface1,
  },
  /** 与 `app.json` / 原生 splash 同色，避免首帧与 JS loading 之间闪一下。 */
  splashHost: {
    backgroundColor: colors.surface1,
  },
  splashOverlay: {
    ...StyleSheet.absoluteFillObject,
    zIndex: 10,
    backgroundColor: colors.surface1,
  },
  stageShell: {
    flex: 1,
    width: '100%',
    position: 'relative',
    overflow: 'hidden',
  },
  homeDockOverlay: {
    ...StyleSheet.absoluteFillObject,
    pointerEvents: 'box-none',
    zIndex: 24,
  },
  homeDockPinned: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
  },
  /** Full viewport — no 16:9 letterboxing (web is full `h-screen`). */
  stage: {
    flex: 1,
    width: '100%',
    backgroundColor: colors.surface1,
    overflow: 'hidden',
  },
  stageLayer: {
    ...StyleSheet.absoluteFillObject,
  },
  /** No `opacity: 0` — use `display` so hidden layer does not participate in alpha compositing. */
  stageLayerHidden: {
    display: 'none',
  },
  stageLayerAbove: {
    zIndex: 1,
  },
  launchOverlay: {
    ...StyleSheet.absoluteFillObject,
    zIndex: 2,
    pointerEvents: 'box-none',
  },
});
