const {
  createRunOncePlugin,
  withAndroidStyles,
  withDangerousMod,
} = require('expo/config-plugins');
const fs = require('fs');
const path = require('path');

/**
 * Android 12+ 默认 Theme.SplashScreen + 居中 icon，与 JS loading 割裂。
 * 改为 AppTheme + 全屏纯色 windowBackground，与 SplashScreen.tsx 首帧 #11131a 对齐。
 */
const PATCHED_STYLE_BLOCK = `  <!-- patched: fullscreen #11131a, no centered icon -->
  <style name="Theme.App.SplashScreen" parent="AppTheme">
    <item name="android:windowBackground">@drawable/splash_launch_background</item>
    <item name="android:windowDrawsSystemBarBackgrounds">true</item>
    <item name="android:statusBarColor">@color/splashscreen_background</item>
    <item name="android:navigationBarColor">@color/splashscreen_background</item>
  </style>`;

const LEGACY_STYLE_RE =
  /  <style name="Theme\.App\.SplashScreen" parent="Theme\.SplashScreen">[\s\S]*?  <\/style>/;

function withAndroidFullscreenSplash(config) {
  config = withAndroidStyles(config, (cfg) => {
    const styles = cfg.modResults?.resources?.style ?? [];
    const idx = styles.findIndex((s) => s.$?.name === 'Theme.App.SplashScreen');
    if (idx < 0) return cfg;

    styles[idx] = {
      $: { name: 'Theme.App.SplashScreen', parent: 'AppTheme' },
      item: [
        {
          $: { name: 'android:windowBackground' },
          _: '@drawable/splash_launch_background',
        },
        {
          $: { name: 'android:windowDrawsSystemBarBackgrounds' },
          _: 'true',
        },
        {
          $: { name: 'android:statusBarColor' },
          _: '@color/splashscreen_background',
        },
        {
          $: { name: 'android:navigationBarColor' },
          _: '@color/splashscreen_background',
        },
        {
          $: {
            name: 'android:windowLayoutInDisplayCutoutMode',
            'tools:targetApi': '28',
          },
          _: 'shortEdges',
        },
      ],
    };
    cfg.modResults.resources.style = styles;
    return cfg;
  });

  return withDangerousMod(config, [
    'android',
    async (cfg) => {
      const stylesPath = path.join(
        cfg.modRequest.platformProjectRoot,
        'app/src/main/res/values/styles.xml',
      );
      if (!fs.existsSync(stylesPath)) return cfg;
      let xml = fs.readFileSync(stylesPath, 'utf8');
      if (xml.includes('splash_launch_background')) return cfg;
      if (!LEGACY_STYLE_RE.test(xml)) return cfg;
      xml = xml.replace(LEGACY_STYLE_RE, PATCHED_STYLE_BLOCK);
      fs.writeFileSync(stylesPath, xml);
      return cfg;
    },
  ]);
}

module.exports = createRunOncePlugin(
  withAndroidFullscreenSplash,
  'with-android-fullscreen-splash',
  '1.2.0',
);
