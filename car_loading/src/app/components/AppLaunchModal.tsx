import { useEffect } from 'react';

type AppLaunchModalProps = {
  appName: string;
  appIcon: React.ReactNode;
  onComplete: () => void;
};

export function AppLaunchModal({ appName, appIcon, onComplete }: AppLaunchModalProps) {
  useEffect(() => {
    const timer = setTimeout(() => {
      onComplete();
    }, 2000);

    return () => clearTimeout(timer);
  }, [onComplete]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="flex flex-col items-center gap-6 animate-in fade-in zoom-in duration-300">
        <div className="w-32 h-32 rounded-3xl bg-gradient-to-br from-[#1a2332] to-[#0f1419] border border-[#00d4aa]/30 flex items-center justify-center shadow-2xl shadow-[#00d4aa]/20 animate-pulse">
          {appIcon}
        </div>
        <div className="text-center">
          <p className="text-xl text-white/90">正在启动</p>
          <p className="text-2xl font-medium bg-gradient-to-r from-[#00d4aa] to-[#00a0ff] bg-clip-text text-transparent mt-1">
            {appName}
          </p>
        </div>
        <div className="flex gap-2">
          <div className="w-2 h-2 rounded-full bg-[#00d4aa] animate-bounce" style={{ animationDelay: '0ms' }}></div>
          <div className="w-2 h-2 rounded-full bg-[#00d4aa] animate-bounce" style={{ animationDelay: '150ms' }}></div>
          <div className="w-2 h-2 rounded-full bg-[#00d4aa] animate-bounce" style={{ animationDelay: '300ms' }}></div>
        </div>
      </div>
    </div>
  );
}
