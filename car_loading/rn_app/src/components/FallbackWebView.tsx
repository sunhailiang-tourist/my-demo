import { useCallback, useRef } from 'react';
import { ActivityIndicator, Platform, StyleSheet, Text, View } from 'react-native';
import { WebView } from 'react-native-webview';
import type { WebView as WebViewType } from 'react-native-webview';

const DEFAULT_WEB_APP_URL =
  Platform.select({
    android: 'http://10.0.2.2:5173',
    ios: 'http://localhost:5173',
    default: 'http://localhost:5173',
  }) ?? 'http://localhost:5173';

const WEB_APP_URL = process.env.EXPO_PUBLIC_WEB_APP_URL?.trim() || DEFAULT_WEB_APP_URL;

const RN_WEBVIEW_ENV_FLAG = `
  window.__RN_WEBVIEW__ = true;
  true;
`;

export function FallbackWebView() {
  const webRef = useRef<WebViewType>(null);

  const focusWebView = useCallback(() => {
    if (Platform.OS === 'android') {
      webRef.current?.requestFocus();
    }
  }, []);

  return (
    <View style={styles.container} pointerEvents="box-none">
      <WebView
        ref={webRef}
        style={styles.webview}
        containerStyle={styles.webview}
        collapsable={false}
        hasTVPreferredFocus
        focusable
        source={{ uri: WEB_APP_URL }}
        javaScriptEnabled
        domStorageEnabled
        mixedContentMode="compatibility"
        allowsFullscreenVideo
        mediaPlaybackRequiresUserAction={false}
        setSupportMultipleWindows={false}
        originWhitelist={['*']}
        nestedScrollEnabled
        overScrollMode="never"
        injectedJavaScriptBeforeContentLoaded={RN_WEBVIEW_ENV_FLAG}
        onLoadEnd={focusWebView}
        startInLoadingState
        renderLoading={() => (
          <View style={styles.centered}>
            <ActivityIndicator size="large" color="#00d4aa" />
            <Text style={styles.message}>Loading web app...</Text>
            <Text style={styles.message}>URL: {WEB_APP_URL}</Text>
          </View>
        )}
        renderError={() => (
          <View style={styles.centered}>
            <Text style={styles.errorTitle}>Failed to load web app</Text>
            <Text style={styles.message}>
              Start your Vite app first: `pnpm dev` in `car_app`.
            </Text>
            <Text style={styles.message}>
              If you use a real device, replace WEB_APP_URL with your LAN IP.
            </Text>
            <Text style={styles.message}>Current URL: {WEB_APP_URL}</Text>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0a0e1a',
  },
  webview: {
    flex: 1,
    backgroundColor: '#0a0e1a',
  },
  centered: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 24,
    backgroundColor: '#0a0e1a',
  },
  errorTitle: {
    color: '#ffffff',
    fontSize: 18,
    fontWeight: '600',
    marginBottom: 8,
  },
  message: {
    color: '#9ca3af',
    textAlign: 'center',
    marginTop: 8,
  },
});

