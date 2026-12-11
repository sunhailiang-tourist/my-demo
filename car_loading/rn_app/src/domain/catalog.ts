import type { AppInfo } from './types';

export const catalogApps: AppInfo[] = [
  {
    id: 'ktv',
    name: 'KTV',
    icon: '🎤',
    description: '车载K歌系统，支持海量曲库，专业音效处理，让每一次驾驶都充满歌声',
    requiredDevice: {
      name: 'TOMAS CHARAT DIFFUSER',
      price: 899,
      image:
        'https://images.unsplash.com/photo-1589492477829-5e65395b66cc?w=400&h=300&fit=crop',
      description:
        '专业级车载无线话筒，支持降噪、混响、双麦克风同时使用，音质清晰饱满',
    },
  },
  {
    id: 'game',
    name: '游戏中心',
    icon: '🎮',
    description: '车载游戏平台，多款精品游戏等你体验，休息时刻的最佳伴侣',
    requiredDevice: {
      name: 'TOMAS CHARAT DIFFUSER',
      price: 599,
      image:
        'https://images.unsplash.com/photo-1606144042614-b2417e99c4e3?w=400&h=300&fit=crop',
      description:
        '无线蓝牙游戏手柄，双手柄设计，支持多人对战，让驾驶间隙更有乐趣',
    },
  },
  {
    id: 'aroma',
    name: '车载香薰',
    icon: '🌸',
    description:
      '智能香氛系统，多种香型可选，打造专属车内氛围，提升驾乘体验',
    requiredDevice: {
      name: 'TOMAS CHARAT DIFFUSER',
      price: 88000,
      image:
        'https://images.unsplash.com/photo-1603006905003-be475563bc59?w=400&h=300&fit=crop',
      description:
        '智能香薰扩散器，支持定时、浓度调节、多香型切换，让车内空气始终清新宜人',
    },
  },
  {
    id: 'smartdrive',
    name: '智驾',
    icon: '🚗',
    description:
      '智能驾驶辅助系统，自适应巡航、车道保持，让每一次出行更安全',
    requiredDevice: {
      name: 'TOMAS CHARAT DIFFUSER',
      price: 1299,
      image:
        'https://images.unsplash.com/photo-1610768764270-790fbec18178?w=400&h=300&fit=crop',
      description:
        '高精度摄像头+雷达传感器，实现L2级智能驾驶辅助，为您的出行保驾护航',
    },
  },
];

