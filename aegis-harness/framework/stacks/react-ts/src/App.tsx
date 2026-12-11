/**
 * 脚手架首页。
 * 作用：确认前端托管落盘；后续页面替换本组件。
 * 业务关联：frontend lane · Aegis 步步流。
 * 上游：main.tsx。
 * 下游：路由/页面（待扩展）。
 */
export function App() {
  return (
    <main style={{ fontFamily: "Georgia, serif", padding: "2rem" }}>
      <h1>Aegis Hosted Web</h1>
      <p>本应用落在 src/apps/web，写码受 frontend lane stamp 托管。</p>
    </main>
  );
}
