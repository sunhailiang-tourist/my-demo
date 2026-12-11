import { AppInfo } from '../App';
import { StatusBar } from './StatusBar';
import { BottomNav } from './BottomNav';
import { KTVIcon, GameIcon, AromaIcon } from './AppIcons';

type AppDetailProps = {
  app: AppInfo;
  onPurchase: () => void;
  onBack: () => void;
};

const appIconMap: Record<string, React.ReactNode> = {
  ktv: <KTVIcon />,
  game: <GameIcon />,
  aroma: <AromaIcon />,
};

export function AppDetail({ app, onPurchase, onBack }: AppDetailProps) {
  const icon = appIconMap[app.id];

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-[#0a0e1a] via-[#0f1419] to-[#1a1e2e]">
      <StatusBar />

      <div className="flex-1 overflow-y-auto pb-24">
        <div className="px-8 py-6">
          <button onClick={onBack} className="flex items-center gap-2 text-[#9ca3af] hover:text-[#00d4aa] transition-colors mb-6">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
            <span className="text-sm">返回</span>
          </button>

          <div className="max-w-4xl mx-auto">
            <div className="bg-gradient-to-br from-[#1a2332]/80 to-[#0f1419]/80 backdrop-blur-sm border border-[#2a3441]/50 rounded-3xl p-8 mb-6">
              <div className="flex items-start gap-6">
                <div>{icon}</div>
                <div className="flex-1">
                  <h1 className="text-3xl font-medium text-white/90 mb-3">{app.name}</h1>
                  <p className="text-[#9ca3af] leading-relaxed">{app.description}</p>
                </div>
              </div>
            </div>

            <div className="bg-gradient-to-br from-[#00d4aa]/10 to-[#00a0ff]/10 border border-[#00d4aa]/30 rounded-2xl p-5 mb-6">
              <div className="flex items-start gap-3">
                <svg className="w-6 h-6 text-[#00d4aa] mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div>
                  <h3 className="font-medium text-[#00d4aa] mb-1">需要购买配套设备</h3>
                  <p className="text-sm text-[#e5e7eb]">
                    使用 {app.name} 需要配套的专用设备，购买后即可开通使用
                  </p>
                </div>
              </div>
            </div>

            <div className="bg-gradient-to-br from-[#1a2332]/80 to-[#0f1419]/80 backdrop-blur-sm border border-[#2a3441]/50 rounded-3xl overflow-hidden">
              <img
                src={app.requiredDevice.image}
                alt={app.requiredDevice.name}
                className="w-full h-80 object-cover"
              />
              <div className="p-8">
                <div className="flex items-start justify-between mb-6">
                  <div>
                    <h2 className="text-2xl font-medium text-white/90 mb-2">{app.requiredDevice.name}</h2>
                    <p className="text-[#9ca3af] leading-relaxed">{app.requiredDevice.description}</p>
                  </div>
                </div>

                <div className="mb-8">
                  <div className="text-4xl font-medium bg-gradient-to-r from-[#00d4aa] to-[#00a0ff] bg-clip-text text-transparent">
                    ¥{app.requiredDevice.price.toFixed(2)}
                  </div>
                </div>

                <div className="space-y-4 mb-8">
                  <h3 className="text-sm font-medium text-[#9ca3af] mb-4">产品特性</h3>
                  <div className="flex items-center gap-3">
                    <div className="w-6 h-6 rounded-full bg-gradient-to-br from-[#00d4aa]/20 to-[#00a0ff]/20 flex items-center justify-center">
                      <svg className="w-4 h-4 text-[#00d4aa]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                      </svg>
                    </div>
                    <span className="text-sm text-[#e5e7eb]">专为车载环境设计</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="w-6 h-6 rounded-full bg-gradient-to-br from-[#00d4aa]/20 to-[#00a0ff]/20 flex items-center justify-center">
                      <svg className="w-4 h-4 text-[#00d4aa]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                      </svg>
                    </div>
                    <span className="text-sm text-[#e5e7eb]">无线连接，即插即用</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="w-6 h-6 rounded-full bg-gradient-to-br from-[#00d4aa]/20 to-[#00a0ff]/20 flex items-center justify-center">
                      <svg className="w-4 h-4 text-[#00d4aa]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                      </svg>
                    </div>
                    <span className="text-sm text-[#e5e7eb]">一次购买，永久使用</span>
                  </div>
                </div>

                <button
                  onClick={onPurchase}
                  className="w-full bg-gradient-to-r from-[#00d4aa] to-[#00a0ff] text-white py-4 rounded-2xl font-medium text-lg hover:shadow-xl hover:shadow-[#00d4aa]/20 transition-all"
                >
                  立即购买开通
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <BottomNav />
    </div>
  );
}
