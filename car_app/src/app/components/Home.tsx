import { AppInfo } from '../App';
import { StatusBar } from './StatusBar';
import { BottomNav } from './BottomNav';
import { KTVIcon, GameIcon, AromaIcon, SmartDriveIcon } from './AppIcons';

type HomeProps = {
  apps: AppInfo[];
  purchasedApps: Set<string>;
  onAppClick: (app: AppInfo) => void;
};

const appIconMap: Record<string, React.ReactNode> = {
  ktv: <KTVIcon />,
  game: <GameIcon />,
  aroma: <AromaIcon />,
  smartdrive: <SmartDriveIcon />,
};

export function Home({ apps, purchasedApps, onAppClick }: HomeProps) {
  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-[#0a0e1a] via-[#0f1419] to-[#1a1e2e]">
      <StatusBar />

      <div className="flex-1 overflow-y-auto px-8 py-6 pb-24">
        <div className="mb-6">
          <h1 className="text-2xl font-medium text-white/90 mb-2">JDO BYOD 应用</h1>
          <p className="text-sm text-[#9ca3af]">选择应用开启智能车载体验</p>
        </div>

        <div className="grid grid-cols-4 gap-6">
          {apps.map((app) => {
            const icon = appIconMap[app.id];

            return (
              <button
                key={app.id}
                onClick={() => onAppClick(app)}
                className="group relative"
              >
                <div className="relative rounded-3xl bg-gradient-to-br from-[#1a2332]/80 to-[#0f1419]/80 backdrop-blur-sm border border-[#2a3441]/50 p-8 hover:border-[#00d4aa]/50 transition-all duration-300 hover:shadow-xl hover:shadow-[#00d4aa]/10 hover:-translate-y-1">
                  <div className="flex flex-col items-center gap-4">
                    <div className="group-hover:scale-110 transition-transform duration-300">
                      {icon}
                    </div>
                    <div className="text-center">
                      <h3 className="text-lg font-medium text-white/90 mb-1">{app.name}</h3>
                      <p className="text-sm text-[#6b7280] leading-relaxed">{app.description}</p>
                    </div>
                  </div>
                </div>
              </button>
            );
          })}

          <button className="rounded-3xl bg-gradient-to-br from-[#1a2332]/40 to-[#0f1419]/40 backdrop-blur-sm border-2 border-dashed border-[#2a3441]/50 p-8 hover:border-[#00d4aa]/30 transition-all duration-300 flex items-center justify-center group">
            <div className="flex flex-col items-center gap-3 text-[#6b7280] group-hover:text-[#00d4aa] transition-colors">
              <svg className="w-12 h-12" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
              </svg>
              <span className="text-sm">更多应用</span>
            </div>
          </button>
        </div>
      </div>

      <BottomNav />
    </div>
  );
}
