#!/usr/bin/env node
/**
 * expo prebuild 会由 expo-splash-screen 写回 Theme.SplashScreen 小图标模式；
 * 在 prebuild 之后执行本脚本，强制全屏纯色 windowBackground。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const stylesPath = path.join(root, 'android/app/src/main/res/values/styles.xml');

const PATCHED = `  <!-- patched: fullscreen #11131a, no centered icon (see plugins/withAndroidFullscreenSplash.js) -->
  <style name="Theme.App.SplashScreen" parent="AppTheme">
    <item name="android:windowBackground">@drawable/splash_launch_background</item>
    <item name="android:windowDrawsSystemBarBackgrounds">true</item>
    <item name="android:statusBarColor">@color/splashscreen_background</item>
    <item name="android:navigationBarColor">@color/splashscreen_background</item>
  </style>`;

const LEGACY_RE =
  /  <style name="Theme\.App\.SplashScreen" parent="Theme\.SplashScreen">[\s\S]*?  <\/style>/;

function main() {
  if (!fs.existsSync(stylesPath)) {
    console.error('Missing', stylesPath);
    process.exit(1);
  }
  let xml = fs.readFileSync(stylesPath, 'utf8');
  if (xml.includes('splash_launch_background')) {
    console.log('styles.xml already patched');
    return;
  }
  if (!LEGACY_RE.test(xml)) {
    console.error('Could not find Theme.App.SplashScreen block to patch');
    process.exit(1);
  }
  xml = xml.replace(LEGACY_RE, PATCHED);
  fs.writeFileSync(stylesPath, xml);
  console.log('Patched', stylesPath);
}

main();
