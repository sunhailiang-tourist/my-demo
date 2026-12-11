import type { ImageSourcePropType } from 'react-native';

export type ViewType = 'home' | 'checkout' | 'success' | 'orderDetail';

export type PaymentMethod = 'wechat' | 'alipay';

export type AppInfo = {
  id: string;
  name: string;
  icon: string;
  description: string;
  requiredDevice: {
    name: string;
    price: number;
    /** 本地 `require(...)` 或远程 `https://...`（后者会参与 Splash 预取）。 */
    image: ImageSourcePropType;
    description: string;
  };
};

export type Order = {
  orderNumber: string;
  createdAtMs: number;
  paymentMethod: PaymentMethod;
  appId: string;
  amount: number;
};

