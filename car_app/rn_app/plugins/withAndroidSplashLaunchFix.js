const { createRunOncePlugin, withMainActivity } = require('expo/config-plugins');

/**
 * 1. 在 RN 加载 JS 之前就 preventAutoHide，避免 CONTENT_APPEARED 抢先收起原生层。
 * 2. 与全屏 windowBackground 启动图配合，减轻「闪一下桌面再进 loading」。
 */
function withAndroidSplashLaunchFix(config) {
  return withMainActivity(config, (cfg) => {
    const { language } = cfg.modResults;
    let contents = cfg.modResults.contents;

    if (language !== 'kt' && language !== 'kotlin') {
      return cfg;
    }

    if (!contents.includes('SplashScreenManager.registerOnActivity')) {
      return cfg;
    }

    contents = contents.replace(
      '    SplashScreenManager.registerOnActivity(this)',
      `    SplashScreenManager.preventAutoHideCalled = true
    SplashScreenManager.registerOnActivity(this)`,
    );

    cfg.modResults.contents = contents;
    return cfg;
  });
}

module.exports = createRunOncePlugin(
  withAndroidSplashLaunchFix,
  'with-android-splash-launch-fix',
  '1.0.1',
);
