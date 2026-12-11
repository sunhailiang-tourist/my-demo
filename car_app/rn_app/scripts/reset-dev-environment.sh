#!/usr/bin/env bash
# 清掉本机缓存与构建产物后重装依赖，用于排除「环境脏了」导致的异常（如 globalThis.expo 未初始化）。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> Removing node_modules, Metro/Expo caches, Android build dirs"
rm -rf node_modules
rm -rf .expo
rm -rf android/.gradle android/app/build android/build

if command -v watchman >/dev/null 2>&1; then
  echo "==> watchman watch-del-all (ignore errors if unused)"
  watchman watch-del-all 2>/dev/null || true
fi

echo "==> npm install"
npm install

echo "==> Gradle clean (失败不中断，可稍后手动: cd android && ./gradlew clean)"
(cd android && ./gradlew clean) || {
  echo "WARN: ./gradlew clean 失败（常见原因：网络超时）。依赖已重装，可网络稳定后单独执行 Gradle clean。"
}

echo ""
echo "Done. New Architecture is enabled in app.json + android/gradle.properties."
echo "Next (新开终端或先 Ctrl+C 停掉旧 Metro):"
echo "  cd \"$ROOT\" && npx expo start -c"
echo "  cd \"$ROOT\" && npm run android"
