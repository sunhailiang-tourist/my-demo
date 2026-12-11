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
    image: string;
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

