import * as SplashScreen from 'expo-splash-screen';

/**
 * 必须在全局尽早调用（早于首屏 React），否则系统会在根视图就绪后立刻收起原生启动层。
 * MainActivity 里也会提前设 preventAutoHideCalled（见 plugins/withAndroidSplashLaunchFix.js）。
 *
 * 原生层仅为 #11131a 全屏底，与 JS SplashScreen 同色；在 loading 首帧 layout 后再 hide，避免双屏闪动。
 */
void SplashScreen.preventAutoHideAsync();

let nativeSplashHidden = false;

/**
 * 在 loading 淡入开始时调用（非结束时）：底下仍是同色 #11131a，用户感知为「画面淡入」而非硬切。
 */
export function hideNativeSplashWhenJsReady(): void {
  if (nativeSplashHidden) return;
  nativeSplashHidden = true;
  requestAnimationFrame(() => {
    void SplashScreen.hideAsync();
  });
}
