import type { AppInfo } from './types';

export const catalogApps: AppInfo[] = [
  {
    id: 'ktv',
    name: '卡拉OK',
    icon: '🎤',
    description:
      '车载卡拉 OK 娱乐系统，海量正版曲库与专业混响音效，停车小憩或旅途途中，随时开嗓嗨唱',
    requiredDevice: {
      name: 'JDO 车载无线麦克风套装',
      price: 899,
      image: require('../../assets/catalog/device-ktv.jpg'),
      description:
        '车载无线麦克风套装，支持降噪、混响与双麦合唱，人声清晰饱满，车内欢唱更轻松',
    },
  },
  {
    id: 'game',
    name: 'Switch投屏',
    icon: '📺',
    description:
      '将 Nintendo Switch 画面无线投屏至车机大屏，低延迟高清显示，停车或副驾休闲时大屏畅玩更沉浸',
    requiredDevice: {
      name: 'JDO 车载无线投屏接收器',
      price: 599,
      image: require('../../assets/catalog/device-game.jpg'),
      description:
        '车载无线投屏接收器，支持 Switch 等主流设备一键连接，稳定传输、音画同步，即连即玩',
    },
  },
  {
    id: 'aroma',
    name: '车载香薰',
    icon: '🌸',
    description:
      '智能香氛系统，多种香型可选，打造专属车内氛围，提升驾乘体验',
    requiredDevice: {
      name: 'TORRAS 智能车载香薰仪',
      price: 188,
      image: require('../../assets/catalog/device-aroma.jpg'),
      description:
        '智能香薰扩散器，支持定时、浓度调节、多香型切换，让车内空气始终清新宜人',
    },
  },
];
