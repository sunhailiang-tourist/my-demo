import { useState } from "react";
import { HomeNew } from "./components/HomeNew";
import { CheckoutNew } from "./components/CheckoutNew";
import { PaymentSuccessNew } from "./components/PaymentSuccessNew";
import { OrderDetailNew } from "./components/OrderDetailNew";
import { AppLaunchModal } from "./components/AppLaunchModal";
import { SplashScreen } from "./components/SplashScreen";
import {
  KTVIcon,
  GameIcon,
  AromaIcon,
  SmartDriveIcon,
} from "./components/AppIcons";

export type AppInfo = {
  id: string;
  name: string;
  icon: string;
  description: string;
  requiredDevice: {
    name: string;
    price: number;
    image: string;
    description: string;
  };
  isPurchased?: boolean;
};

export type ViewType =
  | "home"
  | "checkout"
  | "success"
  | "orderDetail";

export type PaymentMethod = "wechat" | "alipay";

const appIconMap: Record<string, React.ReactNode> = {
  ktv: <KTVIcon />,
  game: <GameIcon />,
  aroma: <AromaIcon />,
  smartdrive: <SmartDriveIcon />,
};

export default function App() {
  const [isAppLoading, setIsAppLoading] = useState(true);
  const [currentView, setCurrentView] =
    useState<ViewType>("home");
  const [selectedApp, setSelectedApp] =
    useState<AppInfo | null>(null);
  const [purchasedApps, setPurchasedApps] = useState<
    Set<string>
  >(new Set());
  const [launchingApp, setLaunchingApp] =
    useState<AppInfo | null>(null);
  const [currentCategory, setCurrentCategory] =
    useState<string>("atmosphere");
  const [selectedPaymentMethod, setSelectedPaymentMethod] =
    useState<PaymentMethod>("wechat");

  const apps: AppInfo[] = [
    {
      id: "ktv",
      name: "KTV",
      icon: "🎤",
      description:
        "车载K歌系统，支持海量曲库，专业音效处理，让每一次驾驶都充满歌声",
      requiredDevice: {
        name: "TOMAS CHARAT DIFFUSER",
        price: 899,
        image:
          "https://images.unsplash.com/photo-1589492477829-5e65395b66cc?w=400&h=300&fit=crop",
        description:
          "专业级车载无线话筒，支持降噪、混响、双麦克风同时使用，音质清晰饱满",
      },
    },
    {
      id: "game",
      name: "游戏中心",
      icon: "🎮",
      description:
        "车载游戏平台，多款精品游戏等你体验，休息时刻的最佳伴侣",
      requiredDevice: {
        name: "TOMAS CHARAT DIFFUSER",
        price: 599,
        image:
          "https://images.unsplash.com/photo-1606144042614-b2417e99c4e3?w=400&h=300&fit=crop",
        description:
          "无线蓝牙游戏手柄，双手柄设计，支持多人对战，让驾驶间隙更有乐趣",
      },
    },
    {
      id: "aroma",
      name: "车载香薰",
      icon: "🌸",
      description:
        "智能香氛系统，多种香型可选，打造专属车内氛围，提升驾乘体验",
      requiredDevice: {
        name: "TOMAS CHARAT DIFFUSER",
        price: 88000,
        image:
          "https://images.unsplash.com/photo-1603006905003-be475563bc59?w=400&h=300&fit=crop",
        description:
          "智能香薰扩散器，支持定时、浓度调节、多香型切换，让车内空气始终清新宜人",
      },
    },
    {
      id: "smartdrive",
      name: "智驾",
      icon: "🚗",
      description:
        "智能驾驶辅助系统，自适应巡航、车道保持，让每一次出行更安全",
      requiredDevice: {
        name: "TOMAS CHARAT DIFFUSER",
        price: 1299,
        image:
          "https://images.unsplash.com/photo-1610768764270-790fbec18178?w=400&h=300&fit=crop",
        description:
          "高精度摄像头+雷达传感器，实现L2级智能驾驶辅助，为您的出行保驾护航",
      },
    },
  ];

  const handleAppOpen = (app: AppInfo) => {
    const isPurchased = purchasedApps.has(app.id);

    if (isPurchased) {
      setLaunchingApp(app);
    } else {
      setSelectedApp(app);
      setCurrentView("checkout");
    }
  };

  const handlePaymentComplete = (method: PaymentMethod) => {
    if (selectedApp) {
      setPurchasedApps(
        new Set([...purchasedApps, selectedApp.id]),
      );
      setSelectedPaymentMethod(method);
    }
    setCurrentView("success");
  };

  const handleViewOrder = () => {
    setCurrentView("orderDetail");
  };

  const handleBackToHome = () => {
    setCurrentView("home");
    setSelectedApp(null);
  };

  const handleBack = () => {
    setCurrentView("home");
    setSelectedApp(null);
  };

  const handleLaunchComplete = () => {
    setLaunchingApp(null);
  };

  return (
    <div className="w-full h-screen bg-[#0a0e1a] text-white overflow-hidden">
      {isAppLoading && <SplashScreen onComplete={() => setIsAppLoading(false)} />}

      {!isAppLoading && currentView === "home" && (
        <HomeNew
          apps={apps}
          purchasedApps={purchasedApps}
          onAppOpen={handleAppOpen}
          category={currentCategory}
          onCategoryChange={setCurrentCategory}
        />
      )}

      {!isAppLoading && currentView === "checkout" && selectedApp && (
        <CheckoutNew
          app={selectedApp}
          onPaymentComplete={handlePaymentComplete}
          onBack={handleBack}
        />
      )}

      {currentView === "success" && selectedApp && (
        <PaymentSuccessNew
          amount={selectedApp.requiredDevice.price}
          onBackToHome={handleBackToHome}
          onViewOrder={handleViewOrder}
        />
      )}

      {currentView === "orderDetail" && selectedApp && (
        <OrderDetailNew
          app={selectedApp}
          paymentMethod={selectedPaymentMethod}
          onBack={handleBackToHome}
        />
      )}

      {launchingApp && (
        <AppLaunchModal
          appName={launchingApp.name}
          appIcon={appIconMap[launchingApp.id]}
          onComplete={handleLaunchComplete}
        />
      )}
    </div>
  );
}