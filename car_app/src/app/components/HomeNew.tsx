import { useState, useEffect } from 'react';
import { AppInfo } from '../App';
import { StatusBar } from './StatusBar';
import { BottomNav } from './BottomNav';
import { KTVIcon, GameIcon, AromaIcon, SmartDriveIcon } from './AppIcons';

type HomeNewProps = {
  apps: AppInfo[];
  purchasedApps: Set<string>;
  onAppOpen: (app: AppInfo) => void;
  category: string;
  onCategoryChange: (category: string) => void;
};

export type Category = 'music' | 'atmosphere' | 'game';

const appIconMap: Record<string, React.ReactNode> = {
  ktv: <KTVIcon />,
  game: <GameIcon />,
  aroma: <AromaIcon />,
  smartdrive: <SmartDriveIcon />,
};

const categoryMap: Record<string, Category> = {
  ktv: 'music',
  game: 'game',
  aroma: 'atmosphere',
  smartdrive: 'atmosphere',
};

export function HomeNew({ apps, purchasedApps, onAppOpen, category, onCategoryChange }: HomeNewProps) {
  const selectedCategory = category as Category;
  const setSelectedCategory = (cat: Category) => onCategoryChange(cat);
  
  // Initialize with the first app of the selected category synchronously
  const [selectedApp, setSelectedApp] = useState<AppInfo | null>(() => {
    const initialApps = apps.filter(app => categoryMap[app.id] === selectedCategory);
    return initialApps.length > 0 ? initialApps[0] : null;
  });

  useEffect(() => {
    // When category changes, select the first app in that category
    const categoryApps = apps.filter(app => categoryMap[app.id] === selectedCategory);
    if (categoryApps.length > 0) {
      setSelectedApp(categoryApps[0]);
    } else {
      setSelectedApp(null);
    }
  }, [selectedCategory, apps]);

  const categories = [
    { 
      id: 'music' as Category, 
      label: '音乐律动',
      icon: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M9 18V5l12-2v13" />
          <circle cx="6" cy="18" r="3" />
          <circle cx="18" cy="16" r="3" />
        </svg>
      )
    },
    { 
      id: 'atmosphere' as Category, 
      label: '座舱氛围',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 21a9 9 0 0 1-9-9 9 9 0 0 1 9-9 9 9 0 0 1 9 9 9 9 0 0 1-9 9z"/>
          <path d="M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0 -4 0"/>
          <path d="M12 14v7"/>
          <path d="M10 12h-7"/>
          <path d="M14 12h7"/>
        </svg>
      )
    },
    { 
      id: 'game' as Category, 
      label: '游戏休闲',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <rect x="2" y="6" width="20" height="12" rx="2" />
          <path d="M6 12h4" />
          <path d="M8 10v4" />
          <circle cx="15" cy="13" r="1" fill="currentColor" />
          <circle cx="18" cy="11" r="1" fill="currentColor" />
        </svg>
      )
    },
  ];

  const filteredApps = apps.filter(app => categoryMap[app.id] === selectedCategory);

  const handleAppClick = (app: AppInfo) => {
    setSelectedApp(app);
  };

  const handleOpenClick = () => {
    if (selectedApp) {
      onAppOpen(selectedApp);
    }
  };

  const isPurchased = selectedApp ? purchasedApps.has(selectedApp.id) : false;

  return (
    <div className="h-screen flex flex-col bg-[#11131a] overflow-hidden">
      {/* Background radial glow matching the reference image */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-[#262c38]/40 via-[#11131a]/80 to-[#0b0c10] pointer-events-none" />

      <StatusBar />

      <div className="flex-1 flex flex-col overflow-hidden relative z-10">
        {/* Top Header matching JDO style */}
        <div className="w-full flex justify-center pt-6 pb-2 relative shrink-0">
           <h1 className="text-[#e2e4e9] text-xl font-medium tracking-wide">JDO BYOD 应用</h1>
           <div className="absolute right-12 top-6">
             <button className="text-[#888d9a] hover:text-white transition-colors">
               <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                 <path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z" />
                 <circle cx="12" cy="12" r="3" />
               </svg>
             </button>
           </div>
        </div>

        <div className="flex-1 flex items-center justify-center pb-12 px-12">
          <div className="w-full max-w-[1400px] flex gap-10">
            {/* 左侧：分类和产品列表 */}
            <div className="w-[45%] flex flex-col gap-8">
              {/* 分类标签 */}
              <div className="flex gap-4 pl-1">
                {categories.map(category => (
                  <button
                    key={category.id}
                    onClick={() => setSelectedCategory(category.id)}
                    className={`px-5 py-2.5 rounded-full text-[15px] font-medium transition-all flex items-center gap-2 h-[44px] ${
                      selectedCategory === category.id
                        ? 'bg-[#e2e4e9] text-[#11131a] shadow-md'
                        : 'bg-[#292c36]/80 text-[#9ca3af] hover:bg-[#343845] border border-[#3c4150]/30'
                    }`}
                  >
                    {category.icon}
                    {category.label}
                  </button>
                ))}
              </div>

              {/* 产品网格 */}
              <div className="grid grid-cols-2 gap-6">
                {filteredApps.map(app => {
                  const icon = appIconMap[app.id];
                  const isSelected = selectedApp?.id === app.id;

                  return (
                    <button
                      key={app.id}
                      onClick={() => handleAppClick(app)}
                      className={`group relative rounded-[20px] bg-gradient-to-b from-[#4a505f] to-[#2c303c] transition-all duration-300 flex flex-col items-center justify-center p-6 h-[240px] ${
                        isSelected
                          ? 'ring-1 ring-[#7a8398] shadow-lg'
                          : 'opacity-90 hover:opacity-100 border-t border-[#5a6275]'
                      }`}
                    >
                      <div className="flex flex-col items-center gap-6 w-full">
                        <div className="h-32 w-full flex items-center justify-center">
                          {icon}
                        </div>
                        <h3 className="text-[17px] font-medium text-[#d1d5db] tracking-wide">{app.name}</h3>
                      </div>
                    </button>
                  );
                })}

                {/* 占位卡片 */}
                {Array.from({ length: Math.max(0, 4 - filteredApps.length) }).map((_, i) => (
                  <div
                    key={`placeholder-${i}`}
                    className="rounded-[20px] bg-gradient-to-b from-[#3a3f4e] to-[#252834] border-t border-[#4a5060] p-6 flex flex-col items-center justify-center h-[240px]"
                  >
                    <div className="text-center text-[#9ca3af] text-[15px] space-y-2">
                      <div>更多设备</div>
                      <div>敬请期待</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* 右侧：产品详情预览 */}
            <div className="flex-1 flex flex-col">
              {/* Invisible spacer to push the right card down, aligning its top with the left grid's top */}
              <div className="h-[44px] mb-8 shrink-0" />
              
              {selectedApp ? (
                <div className="w-full h-[504px] rounded-[24px] bg-[#292d38] border border-[#3b4050] overflow-hidden flex flex-col shadow-2xl shadow-black/20 relative">
                  <div className="w-full h-[65%] p-3 pb-0">
                    <img
                      src={selectedApp.requiredDevice.image}
                      alt={selectedApp.name}
                      className="w-full h-full object-cover rounded-[16px] rounded-b-none"
                    />
                  </div>
                  <div className="flex-1 p-8 px-8 flex items-start justify-between gap-6">
                    <div className="flex-1 flex flex-col justify-start">
                      <h2 className="text-2xl font-medium text-white mb-3">{selectedApp.name}</h2>
                      <p className="text-[#8e95a5] text-[16px] leading-relaxed line-clamp-2 pr-4">
                        {selectedApp.description}
                      </p>
                    </div>
                    <div className="flex flex-col items-center shrink-0 justify-center w-[160px] self-center">
                      <div className="h-[28px] mb-1 flex items-center justify-center">
                        {!isPurchased && (
                          <span className="text-[#e2e4e9] text-[15px] font-medium tracking-wider">
                            ¥ {selectedApp.requiredDevice.price}
                          </span>
                        )}
                      </div>
                      <button
                        onClick={handleOpenClick}
                        className="w-full bg-gradient-to-b from-[#5c6374] to-[#404654] text-[#e2e4e9] py-3.5 rounded-[16px] font-medium text-[17px] shadow-lg border-t border-[#6b7286] hover:brightness-110 active:scale-95 transition-all whitespace-nowrap"
                      >
                        {isPurchased ? '打开' : '去购买'}
                      </button>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="w-full h-[504px] rounded-[24px] bg-[#292d38] border border-[#3b4050] flex items-center justify-center shadow-2xl shadow-black/20">
                  <div className="text-center text-[#6b7280]">
                    <svg className="w-20 h-20 mx-auto mb-4 opacity-20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5M7.188 2.239l.777 2.897M5.136 7.965l-2.898-.777M13.95 4.05l-2.122 2.122m-5.657 5.656l-2.12 2.122" />
                    </svg>
                    <p className="text-sm">选择左侧应用查看详情</p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="relative z-20 shrink-0">
        <BottomNav />
      </div>
    </div>
  );
}
