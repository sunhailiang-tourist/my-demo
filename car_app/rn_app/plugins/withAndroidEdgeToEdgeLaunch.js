const { createRunOncePlugin, withMainActivity } = require('expo/config-plugins');

/**
 * 启动首帧前 setDecorFitsSystemWindows(false)，避免 splash 先 inset 再全屏导致左上/右下闪边距。
 * 系统栏隐藏延后到 onWindowFocusChanged + post。
 */
const EDGE_TO_EDGE_ON_CREATE = `  private var immersiveBarsApplied = false

  override fun onCreate(savedInstanceState: Bundle?) {
    applyEdgeToEdgeWindowBeforeContent()`;

const APPLY_EDGE_FN = `
  private fun applyEdgeToEdgeWindowBeforeContent() {
    WindowCompat.setDecorFitsSystemWindows(window, false)
    val splashBg = android.graphics.Color.parseColor("#11131a")
    window.statusBarColor = splashBg
    window.navigationBarColor = splashBg
    if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.P) {
      window.attributes = window.attributes.apply {
        layoutInDisplayCutoutMode =
          android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
      }
    }
  }

  private fun applyImmersiveSystemBarsHidden() {
    if (immersiveBarsApplied) return
    immersiveBarsApplied = true
    val controller = androidx.core.view.WindowInsetsControllerCompat(window, window.decorView)
    controller.systemBarsBehavior =
      androidx.core.view.WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
    controller.hide(androidx.core.view.WindowInsetsCompat.Type.systemBars())
  }
`;

function withAndroidEdgeToEdgeLaunch(config) {
  return withMainActivity(config, (cfg) => {
    let contents = cfg.modResults.contents;
    if (contents.includes('applyEdgeToEdgeWindowBeforeContent')) {
      return cfg;
    }

    if (!contents.includes('class MainActivity')) {
      return cfg;
    }

    contents = contents.replace(
      /class MainActivity[^{]*\{/,
      (m) => `${m}\n${APPLY_EDGE_FN.trim()}`,
    );

    contents = contents.replace(
      /override fun onCreate\(savedInstanceState: Bundle\?\) \{/,
      EDGE_TO_EDGE_ON_CREATE,
    );

    contents = contents.replace(
      /\s*super\.onCreate\(null\)\s*\n\s*enableImmersiveFullscreen\(\)/,
      '\n    super.onCreate(null)',
    );

    contents = contents.replace(
      /override fun onWindowFocusChanged\(hasFocus: Boolean\) \{[\s\S]*?\n  \}/,
      `override fun onWindowFocusChanged(hasFocus: Boolean) {
    super.onWindowFocusChanged(hasFocus)
    if (!hasFocus) return
    window.decorView.post { applyImmersiveSystemBarsHidden() }
  }`,
    );

    cfg.modResults.contents = contents;
    return cfg;
  });
}

module.exports = createRunOncePlugin(
  withAndroidEdgeToEdgeLaunch,
  'with-android-edge-to-edge-launch',
  '1.0.0',
);
